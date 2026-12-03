"""Typed values for money and counts in text (spec docs/design/03-numbers-and-coins.md, sections 3.1 to 3.5 and 4.4).

A text receives `money(n, coin)`, `purse(g, s, c)` or `number(n)` instead of a bare integer. Their `__format__` reads
the form from the format spec, so `str.format` in the content loader works unchanged:

    {x:cijfer}   12 koperstukken / 3 goudstukken, 2 zilverstukken en 15 koperstukken
    {x:woord}    twaalf koperstukken / een: 'een koperstuk' with the accent (one_alone)
    {x:beide}    words, then the symbols in brackets: twaalf koperstukken (12 ks)
    {x:kort}     12 ks / 3 gs 2 zs 15 ks (money and purse only)
    {x:Woord}    a form with a capital first letter, for a field at the start of a text (the capital of 'een'
                 loses its accent); every form name works this way: Cijfer, Woord, Beide
    {x:sg|pl}    agreement: the first form when exactly one coin (one count) is printed, else the second
    {x}          bare: the count only, for legacy texts (money and number; a purse has no bare form)

Every Dutch word (nouns, symbols, list words) comes from `resources/content/engine/money.json`. An empty purse has no
printed form: formatting it raises ValueError, a text for it uses its own key. A `money(0, ...)` does print
('0 koperstukken', as the old coin label did); the text author keeps zero out by its own key (spec 3.5).
"""
from taalreiziger.content_loader import load_content
from taalreiziger.language.numbers import capitalize_number_word, format_digits, number_word

CONTENT = load_content(__name__)

KINDS = ('goud', 'zilver', 'koper')   # display order, largest first
NBSP = ' '
FORMS = ('cijfer', 'woord', 'beide', 'kort')


def _noun(coin, n):
    one = n == 1
    if coin == 'koper':
        return CONTENT.text('coin_koper_one') if one else CONTENT.text('coin_koper_many')
    if coin == 'zilver':
        return CONTENT.text('coin_zilver_one') if one else CONTENT.text('coin_zilver_many')
    return CONTENT.text('coin_goud_one') if one else CONTENT.text('coin_goud_many')


def noun(coin, n):
    """The coin noun in the right number for a count (koperstuk for 1, koperstukken otherwise)."""
    return _noun(coin, n)


def symbol(coin):
    """The abbreviation of a coin type (ks, zs, gs)."""
    return _symbol(coin)


def _symbol(coin):
    if coin == 'koper':
        return CONTENT.text('symbol_koper')
    return CONTENT.text('symbol_zilver') if coin == 'zilver' else CONTENT.text('symbol_goud')


def _symbol_part(coin, n):
    return f'{format_digits(n)}{NBSP}{_symbol(coin)}'


def _split(spec):
    """(form, None) for a form name, (None, (first, second)) for agreement, ('', None) for no spec."""
    if '|' in spec:
        first, second = spec.split('|', 1)
        return None, (first, second)
    return spec, None


def _form_of(spec, kind):
    """The lower-case form name and whether it asks for a capital; ValueError for anything else."""
    low = spec.lower()
    if low not in FORMS or spec not in (low, low.capitalize()):
        raise ValueError(f'unknown form {spec!r} for {kind}')
    return low, spec != low


def _apply_capital(text, capital):
    return capitalize_number_word(text) if capital else text


class _Value:
    kind = 'value'

    def __format__(self, spec):
        form, agreement = _split(spec)
        if agreement:
            return agreement[0] if self._plural_count() == 1 else agreement[1]
        if form == '':
            return self._bare()
        name, capital = _form_of(form, self.kind)
        return _apply_capital(self._render(name), capital)

    def __str__(self):
        return self.__format__('')


class money(_Value):
    """An amount: a count of one coin type (`koper`, `zilver`, `goud`)."""
    kind = 'money'

    def __init__(self, n, coin):
        if isinstance(n, bool) or not isinstance(n, int) or n < 0:
            raise ValueError(f'money needs a non-negative int, got {n!r}')
        if coin not in KINDS:
            raise ValueError(f'unknown coin type {coin!r}')
        self.n, self.coin = n, coin

    def __repr__(self):
        return f'money({self.n}, {self.coin!r})'

    def __eq__(self, other):
        return isinstance(other, money) and (self.n, self.coin) == (other.n, other.coin)

    def __hash__(self):
        return hash((self.n, self.coin))

    def _plural_count(self):
        return self.n

    def _bare(self):
        return format_digits(self.n)

    def _render(self, form):
        n, coin = self.n, self.coin
        noun = _noun(coin, n)
        if form == 'cijfer':
            return f'{format_digits(n)} {noun}'
        if form == 'woord':
            return f'{number_word(n)} {noun}'
        if form == 'kort':
            return _symbol_part(coin, n)
        return f'{number_word(n)} {noun} ({_symbol_part(coin, n)})'


class purse(_Value):
    """A set of coins (the purse, coins handed over, change): counts of gold, silver and copper."""
    kind = 'purse'

    def __init__(self, g=0, s=0, c=0):
        if isinstance(g, dict):
            counts = g
            g, s, c = (counts.get(kind, 0) for kind in KINDS)
        for n in (g, s, c):
            if isinstance(n, bool) or not isinstance(n, int) or n < 0:
                raise ValueError(f'purse needs non-negative ints, got {(g, s, c)!r}')
        self.counts = {'goud': g, 'zilver': s, 'koper': c}

    @classmethod
    def of(cls, counts):
        """From a purse, handed or change dict (`{'goud': g, 'zilver': s, 'koper': c}`, missing kinds are 0)."""
        return cls(counts)

    def __repr__(self):
        return 'purse({goud}, {zilver}, {koper})'.format(**self.counts)

    def __eq__(self, other):
        return isinstance(other, purse) and self.counts == other.counts

    def __hash__(self):
        return hash(tuple(self.counts.values()))

    def parts(self):
        """(coin, count) for every kind held, gold first."""
        return [(kind, self.counts[kind]) for kind in KINDS if self.counts[kind]]

    def _plural_count(self):
        return sum(n for _, n in self.parts())

    def _bare(self):
        raise ValueError('a purse has no bare form: give it a form (cijfer, woord, beide or kort)')

    def _render(self, form):
        parts = self.parts()
        if not parts:
            raise ValueError('an empty purse has no printed form: use a text of its own')
        if form == 'kort':
            return ' '.join(_symbol_part(kind, n) for kind, n in parts)
        words = [money(n, kind)._render('woord' if form in ('woord', 'beide') else 'cijfer') for kind, n in parts]
        text = CONTENT.text('list_comma').join(words[:-1]) + CONTENT.text('list_and') + words[-1] if len(words) > 1 \
            else words[0]
        if form == 'beide':
            return f'{text} ({self._render("kort")})'
        return text


class number(_Value):
    """A plain count that is not money."""
    kind = 'number'

    def __init__(self, n):
        if isinstance(n, bool) or not isinstance(n, int) or n < 0:
            raise ValueError(f'number needs a non-negative int, got {n!r}')
        self.n = n

    def __repr__(self):
        return f'number({self.n})'

    def __eq__(self, other):
        return isinstance(other, number) and self.n == other.n

    def __hash__(self):
        return hash(self.n)

    def _plural_count(self):
        return self.n

    def _bare(self):
        return format_digits(self.n)

    def _render(self, form):
        if form == 'cijfer':
            return format_digits(self.n)
        if form == 'woord':
            return number_word(self.n)
        if form == 'beide':
            return f'{number_word(self.n)} ({format_digits(self.n)})'
        raise ValueError('a count has no kort form')


def copper(n):
    """A copper amount as a typed `money` value (for texts that print it with a form: `{pay:cijfer}`)."""
    return money(n, 'koper')


def label(n, coin='koper'):
    """The amount in the `cijfer` form (the legacy `{coin_label}`); copper unless a coin type is given."""
    return format(money(n, coin), 'cijfer')


def purse_of(counts):
    """A purse value from a purse, handed or change dict."""
    return purse.of(counts)


def purse_text(counts, form='cijfer'):
    """The purse in a form, or the text of its own for an empty purse (no printed form exists for that)."""
    value = purse.of(counts)
    return format(value, form) if value.parts() else CONTENT.text('purse_empty')


def purse_short(counts):
    """The purse in the short form (the inventory and the character sheet), or the short text for an empty purse."""
    value = purse.of(counts)
    return format(value, 'kort') if value.parts() else CONTENT.text('purse_none_short')


def wrong_noun_number(n, noun):
    """The refusal for the right amount with the coin noun in the wrong number (the content key may be absent: KeyError)."""
    return CONTENT.feedback('wrong_noun_number', n=n, noun=noun)


def wrong_coin(amount):
    """The pointer for an amount in another coin than the text uses (the content key may be absent: KeyError)."""
    return CONTENT.feedback('wrong_coin', amount=amount)


def change_line(handed, change):
    """The change line (spec 4.3), or '' when no change is given."""
    value = purse.of(change)
    if not value.parts():
        return ''
    return CONTENT.text('change_line', handed=purse.of(handed), change=value)


def announce_change(paid):
    """Print the change line for the (handed, change) pair that `purse.pay` returned; nothing for an exact payment."""
    line = change_line(*paid)
    if line:
        print(line)
