"""Accepted answers generated from an amount (spec docs/design/03-numbers-and-coins.md, section 3.6).

An answer entry in a content file may hold fields in braces: "afhalen {price_afhalen} 12". `expand` turns every
such entry into the closed set of strings the slot accepts and leaves entries without a field untouched, so that
matching stays exact-string and the amount in an answer is always the amount the text prints.

For a money amount the slot accepts: the digits (12, 12.000 and 12000), the number word (with or without accents:
een, een; the hundreds form, optional en, eenhonderd as the number parser reads them), each of these followed by the
coin noun in the correct number or by the abbreviation (12 ks, 12ks). For a `number` the digits and the word.

`find_slip` recognises the two refused forms: the wrong noun number ('1 koperstukken', '12 koperstuk') and an amount in
another coin than the text uses ('12 zilverstukken', '30 koperstukken' for 3 zilverstukken). `refusal_text` gives the
message from resources/content/engine/money.json (feedback keys `wrong_noun_number` and `wrong_coin`) or None when the key
is not there yet (the caller then treats the reply as an ordinary wrong answer).
"""
import itertools
import re
from dataclasses import dataclass

from taalreiziger.content_loader import load_content
from taalreiziger.records import economy
from taalreiziger.engine import money as money_format
from taalreiziger.language.answer_quality import normalize
from taalreiziger.language.numbers import MAX_NUMBER, number_word, spellings

CONTENT = load_content('taalreiziger.engine.money')
_FIELD = re.compile(r'\{([A-Za-z_][A-Za-z0-9_]*)\}')


@dataclass(frozen=True)
class Slip:
    """A refused answer: kind 'noun_number' or 'coin'; `typed` the number as typed, `noun` the correct coin noun
    for the amount, `amount` the amount of the text in the `cijfer` form."""
    kind: str
    typed: str
    noun: str
    amount: str


def _as_money(value):
    """An engine money, an economy Money (amount, coin) or a number; (count, coin or None)."""
    if isinstance(value, money_format.money):
        return value.n, value.coin
    if isinstance(value, money_format.number):
        return value.n, None
    if isinstance(value, tuple) and len(value) == 2:
        return value[0], value[1]
    raise TypeError(f'not an amount: {value!r}')


def _number_forms(n):
    """Every spelling of n the parser reads (numbers.spellings), normalised."""
    return sorted({normalize(f) for f in spellings(n)})


def variants(value):
    """The closed set of normalised strings an amount slot accepts (a sorted tuple)."""
    n, coin = _as_money(value)
    out = set()
    for form in _number_forms(n):
        out.add(form)
        if coin:
            out.add(f'{form} {money_format.noun(coin, n)}')
            out.add(f'{form} {money_format.symbol(coin)}')
            if form.isdigit():
                out.add(f'{form}{money_format.symbol(coin)}')
    return tuple(sorted(out))


def _echo(form, n):
    """The number as the refusal prints it: the digits when the player typed digits, else the correct word for n
    (never the normalised spelling the player typed: tweeentwintig, een)."""
    return form if form[:1].isdigit() else number_word(n)


def _slip_variants(value):
    """{normalised string: (kind, typed number)} for the refused forms of an amount."""
    n, coin = _as_money(value)
    out = {}
    if not coin or n > MAX_NUMBER:
        return out
    wrong = money_format.noun(coin, 2 if n == 1 else 1)
    for form in _number_forms(n):
        out[f'{form} {wrong}'] = ('noun_number', _echo(form, n))
    rate = economy.rate(coin)
    for other in economy.COIN_TYPES:
        if other == coin:
            continue
        total = n * rate
        if total % economy.rate(other):
            counts = {n}
        else:
            counts = {n, total // economy.rate(other)}
        for count in sorted(c for c in counts if c <= MAX_NUMBER):
            for form in _number_forms(count):
                for noun_n in (1, 2):
                    out.setdefault(f'{form} {money_format.noun(other, noun_n)}', ('coin', _echo(form, count)))
                out.setdefault(f'{form} {money_format.symbol(other)}', ('coin', _echo(form, count)))
    return out


def field_ref(name):
    """The field marker for a name, for code that builds an answer template (`price` -> `{price}`)."""
    return '{' + name + '}'


def _names(template):
    return _FIELD.findall(template)


def _fill(template, choices):
    """All fillings of a template; choices: {field: iterable of strings}. Normalised."""
    names = list(dict.fromkeys(_names(template)))
    for combo in itertools.product(*(choices[name] for name in names)):
        text = template
        for name, value in zip(names, combo):
            text = text.replace('{' + name + '}', value)
        yield normalize(text)


def expand(answers, **fields):
    """The answers with every field entry expanded; entries without a field stay as they are. Order is kept and
    duplicates are dropped. A field the entry names but `fields` lacks raises KeyError (a content error)."""
    out = []
    for answer in answers:
        if not _names(answer):
            out.append(answer)
            continue
        missing = [name for name in _names(answer) if name not in fields]
        if missing:
            raise KeyError(f'answer {answer!r} uses unknown field {missing[0]!r}')
        out.extend(_fill(answer, {name: variants(fields[name]) for name in _names(answer)}))
    return tuple(dict.fromkeys(out))


def find_slip(reply, answers, **fields):
    """A Slip when the reply is exactly an answer with one amount replaced by a refused form; None for a correct
    reply, for anything else wrong, and for answers without a field."""
    text = normalize(reply)
    if text in set(expand(answers, **fields)):
        return None
    for template in answers:
        names = list(dict.fromkeys(_names(template)))
        for target in names:
            slips = _slip_variants(fields[target])
            choices = {name: variants(fields[name]) for name in names if name != target}
            for slip_text, (kind, typed) in slips.items():
                choices[target] = (slip_text,)
                if text in set(_fill(template, choices)):
                    n, coin = _as_money(fields[target])
                    return Slip(kind, typed, money_format.noun(coin, n), format(money_format.money(n, coin), 'cijfer'))
    return None


def refusal_text(slip):
    """The message for a slip, or None when the content key does not exist yet."""
    try:
        if slip.kind == 'noun_number':
            return money_format.wrong_noun_number(n=slip.typed, noun=slip.noun)
        return money_format.wrong_coin(amount=slip.amount)
    except KeyError:
        return None


def form_refusal(slip):
    """The refusal to print instead of counting an attempt: the wrong-noun-number message, else None (no slip of
    that kind, or the content key is not there yet: the reply is then an ordinary wrong answer)."""
    return refusal_text(slip) if slip and slip.kind == 'noun_number' else None


def coin_pointer(slip):
    """The pointer to print after the quest's own wrong-amount feedback: the wrong-coin message, else None."""
    return refusal_text(slip) if slip and slip.kind == 'coin' else None
