"""Five regional arcs joining practical language with local consequences."""
from taalreiziger.records.economy import amount as economy_amount
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

from dataclasses import dataclass

from taalreiziger.terminal_colors import spoken_line
from taalreiziger.language.answer_quality import strip_article
from taalreiziger.quests.linked_quest import Source, Stage


@dataclass(frozen=True)
class Arc:
    TITLE: str
    CITY: str
    STAGES: tuple[Stage, ...]


class Mediation(Stage):
    """A proposal draws a counteroffer before the player commits to terms."""

    counteroffers = {
        'terugbetaling': (
            CONTENT.text('counteroffers_terugbetaling_1'),
            CONTENT.text('counteroffers_terugbetaling_2'),
        ),
        'tegoed': (
            CONTENT.text('counteroffers_tegoed_1'),
            CONTENT.text('counteroffers_tegoed_2'),
        ),
    }

    def perform(self, game, action):
        state = self.state(game.s)
        if state.get('complete') or game.s['room'] != self.START:
            return super().perform(game, action)
        if action in {'start', 'lees'}:
            super().perform(game, action)
            print(CONTENT.text('perform_print_3'))
            return True
        if action.startswith('voorstel '):
            if len(state.get('sources', ())) != len(self.sources):
                print(CONTENT.text('perform_print_4'))
                return True
            proposal = action.removeprefix('voorstel ')
            if proposal not in self.counteroffers:
                print(CONTENT.text('perform_print_5'))
                return True
            state['proposal'] = proposal
            state.pop('checked', None)
            state.pop('result', None)
            game.save()
            print(self.counteroffers[proposal][0])
            return True
        if action == 'reactie':
            if 'proposal' in state:
                print(self.counteroffers[state['proposal']][0])
            else:
                print(CONTENT.text('perform_print_6'))
            return True
        if action.startswith('antwoord '):
            if 'proposal' not in state:
                print(CONTENT.text('perform_print_7'))
                return True
            answer = action.removeprefix('antwoord ').rstrip('.!?')
            if answer != self.counteroffers[state['proposal']][1] and (
                answer in self.answers or any(answer in options for options, _ in self.alternatives)
            ):
                state['attempts'] = state.get('attempts', 0) + 1
                game.save()
                print(CONTENT.text('perform_print_8'))
                return True
        return super().perform(game, action)


class SettlementReply(Stage):
    def observe(self, game, command):
        verb, _, subject = command.partition(' ')
        if (game.s['room'] == self.START and verb in {'onderzoek', 'bekijk'}
                and strip_article(subject) in {'privébrief', 'privebrief'}):
            if not self.state(game.s).get('complete'):
                print(CONTENT.text('observe_print'))
                return True
            terms = PORT.STAGES[1].outcome_text(PORT.STAGES[1].state(game.s))
            print(CONTENT.text('observe_print_2_message', terms=terms))
            return True
        return super().observe(game, command)


class WitnessInterview(Stage):
    trails = {
        'richting': (
            CONTENT.text('trails_richting_1'),
            CONTENT.text('trails_richting_2'),
            Source('onderzoek het routeblad',
                CONTENT.text('trails_richting_3_text'),
                'medium_detail_trail_road', CONTENT.text('trails_richting_3_location')),
            (CONTENT.text('trails_richting_4_1'), CONTENT.text('trails_richting_4_2')),
        ),
        'kenmerk': (
            CONTENT.text('trails_kenmerk_1'),
            CONTENT.text('trails_kenmerk_2'),
            Source('onderzoek de vatenlijst',
                CONTENT.text('trails_kenmerk_3_text'),
                'medium_detail_trail_cargo', CONTENT.text('trails_kenmerk_3_location')),
            (CONTENT.text('trails_kenmerk_4_1'), CONTENT.text('trails_kenmerk_4_2')),
        ),
    }

    def show_questions(self):
        for key, (question, *_) in self.trails.items():
            print(CONTENT.text('show_questions_print', key=key, question=question))
        print(CONTENT.text('show_questions_print_2'))

    def observe(self, game, command):
        verb, _, subject = command.partition(' ')
        for key, (_, _, source, _) in self.trails.items():
            if (game.s['room'] == source.room and verb in {'onderzoek', 'bekijk'}
                    and strip_article(subject) == strip_article(source.command[10:])):
                state = self.state(game.s)
                if state.get('lead') != key:
                    print(CONTENT.text('observe_print_3'))
                    return True
                if not state.get('lead_read'):
                    state['lead_read'] = True
                    game.save()
                print(source.display())
                return True
        return super().observe(game, command)

    def perform(self, game, action):
        state = self.state(game.s)
        if state.get('complete') or game.s['room'] != self.START:
            return super().perform(game, action)
        if action in {'start', 'lees'}:
            super().perform(game, action)
            self.show_questions()
            if state.get('lead'):
                _, reply, source, _ = self.trails[state['lead']]
                print(spoken_line(reply))
                print(CONTENT.text('perform_print_2', command=source.command, location=source.location))
            return True
        if action.startswith('vraag '):
            if len(state.get('sources', [])) != len(self.sources):
                print(CONTENT.text('perform_print_9'))
                return True
            lead = action.removeprefix('vraag ')
            if lead == 'nummer':
                print(spoken_line(CONTENT.text('perform_print_spoken_line')))
                return True
            if lead not in self.trails:
                self.show_questions()
                return True
            if state.get('lead') != lead:
                state.update(lead=lead, lead_read=False, checked=False)
                state.pop('result', None)
                game.save()
            _, reply, source, _ = self.trails[lead]
            print(spoken_line(reply))
            print(CONTENT.text('perform_print', command=source.command, location=source.location))
            return True
        if action.startswith('antwoord ') and len(state.get('sources', [])) == len(self.sources):
            if not state.get('lead_read'):
                print(CONTENT.text('perform_print_10'))
                return True
            _, _, _, answers = self.trails[state['lead']]
            reply = action.removeprefix('antwoord ').rstrip('.!?')
            if reply not in answers and (
                reply in self.answers or any(reply in variants for variants, _ in self.alternatives)
            ):
                state['attempts'] = state.get('attempts', 0) + 1
                game.save()
                print(CONTENT.text('perform_print_11'))
                return True
        return super().perform(game, action)


def stage(key, title, level, location, fixture, first, other_location, other_fixture, second,
          goal, prompt, answers, hint, result, followup, draft, reward=economy_amount('quests', 'medium.default_reward', 'reward'), *, alternatives=(), cls=Stage):
    start = 'medium_' + key.replace(':', '_')
    return cls(
        'medium:' + key, title, level, start,
        (Source('onderzoek ' + fixture, first), Source(
            'onderzoek ' + other_fixture, second, start + '_source', other_location + CONTENT.text('stage_return_2_location'))),
        goal, prompt, answers, hint, result, followup, reward, location,
        draft, 'besluitbriefje', 'koerier', alternatives,
    )


PORT = Arc(CONTENT.text('port'), CONTENT.text('port_4'), (
    stage('billing:counts', CONTENT.text('port_1_2'), 'A2', CONTENT.text('port_1_3'),
          'het telblad', CONTENT.text('port_1_4'),
          CONTENT.text('port_1_5'), 'de voorlopige rekening',
          CONTENT.text('port_1_6'),
          CONTENT.text('port_1_7'),
          CONTENT.text('port_1_8'),
          CONTENT.answers('port_1'), CONTENT.text('port_1_9'),
          CONTENT.text('port_1_10'),
          CONTENT.text('port_1_11'),
          CONTENT.text('port_1_12'), reward=economy_amount('quests', 'medium:billing:counts', 'reward')),
    stage('billing:terms', CONTENT.text('port_2_2'), 'B1', CONTENT.text('port_2_3'),
          'het schriftelijke bezwaar', CONTENT.text('port_2_4'),
          CONTENT.text('port_2_5'), 'de kasregel',
          CONTENT.text('port_2_6'),
          CONTENT.text('port_2_7'),
          CONTENT.text('port_2_8'),
          CONTENT.answers('port_2'), CONTENT.text('port_2_9'),
          CONTENT.text('port_2_10'),
          CONTENT.text('port_2_11'),
          CONTENT.text('port_2_12'), reward=economy_amount('quests', 'medium:billing:terms', 'reward'),
          alternatives=((CONTENT.answers('port_2_alternatives_1_answers'), CONTENT.text('port_alternatives_1_2')),), cls=Mediation),
    stage('billing:reply', CONTENT.text('port_3_2'), 'B1', CONTENT.text('port_3_3'),
          'het verzoek van de leverancier', CONTENT.text('port_3_4'),
          CONTENT.text('port_3_5'), 'de twee adressen',
          CONTENT.text('port_3_6'),
          CONTENT.text('port_3_7'),
          CONTENT.text('port_3_8'),
          CONTENT.answers('port_3'), CONTENT.text('port_3_9'),
          CONTENT.text('port_3_10'),
          CONTENT.text('port_3_11'),
          CONTENT.text('port_3_12'), reward=economy_amount('quests', 'medium:billing:reply', 'reward'), cls=SettlementReply),
))

NOTICES = Arc(CONTENT.text('notices'), CONTENT.text('notices_4'), (
    stage('notice:public', CONTENT.text('notices_1_2'), 'A2', CONTENT.text('notices_1_3'),
          'het lezingenblad', CONTENT.text('notices_1_4'),
          CONTENT.text('notices_1_5'), 'het bezoekersbriefje', CONTENT.text('notices_1_6'),
          CONTENT.text('notices_1_7'),
          CONTENT.text('notices_1_8'), CONTENT.answers('notices_1'), CONTENT.text('notices_1_9'),
          CONTENT.text('notices_1_10'),
          CONTENT.text('notices_1_11'),
          CONTENT.text('notices_1_12'), reward=economy_amount('quests', 'medium:notice:public', 'reward')),
    stage('notice:arrival', CONTENT.text('notices_2_2'), 'B1', CONTENT.text('notices_2_3'),
          'het vraagbriefje', CONTENT.text('notices_2_4'),
          CONTENT.text('notices_2_5'), 'het toegangsblad', CONTENT.text('notices_2_6'),
          CONTENT.text('notices_2_7'),
          CONTENT.text('notices_2_8'), CONTENT.answers('notices_2'),
          CONTENT.text('notices_2_9'),
          CONTENT.text('notices_2_10'),
          CONTENT.text('notices_2_11'),
          CONTENT.text('notices_2_12'), reward=economy_amount('quests', 'medium:notice:arrival', 'reward')),
    stage('notice:revision', CONTENT.text('notices_3_2'), 'B2', CONTENT.text('notices_3_3'),
          'het oude aankondigingsblad', CONTENT.text('notices_3_4'),
          CONTENT.text('notices_3_5'), 'de nieuwe mededeling',
          CONTENT.text('notices_3_6'),
          CONTENT.text('notices_3_7'),
          CONTENT.text('notices_3_8'),
          CONTENT.answers('notices_3'), CONTENT.text('notices_3_9'),
          CONTENT.text('notices_3_10'),
          CONTENT.text('notices_3_11'),
          CONTENT.text('notices_3_12'), reward=economy_amount('quests', 'medium:notice:revision', 'reward')),
))

REPAIR = Arc(CONTENT.text('repair'), CONTENT.text('repair_4'), (
    stage('passage:needs', CONTENT.text('repair_1_2'), 'A2', CONTENT.text('repair_1_3'),
          'het bewonersverzoek', CONTENT.text('repair_1_4'),
          CONTENT.text('repair_1_5'), 'de leverafspraak',
          CONTENT.text('repair_1_6'),
          CONTENT.text('repair_1_7'),
          CONTENT.text('repair_1_8'),
          CONTENT.answers('repair_1'), CONTENT.text('repair_1_9'),
          CONTENT.text('repair_1_10'),
          CONTENT.text('repair_1_11'),
          CONTENT.text('repair_1_12'), reward=economy_amount('quests', 'medium:passage:needs', 'reward')),
    stage('passage:choice', CONTENT.text('repair_2_2'), 'B1', CONTENT.text('repair_2_3'),
          'de prioriteitenkaart', CONTENT.text('repair_2_4'),
          CONTENT.text('repair_2_5'), 'het padadvies',
          CONTENT.text('repair_2_6'),
          CONTENT.text('repair_2_7'),
          CONTENT.text('repair_2_8'),
          CONTENT.answers('repair_2'), CONTENT.text('repair_2_9'),
          CONTENT.text('repair_2_10'),
          CONTENT.text('repair_2_11'),
          CONTENT.text('repair_2_12'), reward=economy_amount('quests', 'medium:passage:choice', 'reward'),
          alternatives=((CONTENT.answers('repair_2_alternatives_1_answers'),
                         CONTENT.text('repair_alternatives_1_2')),)),
    stage('passage:separate', CONTENT.text('repair_3_2'), 'B1', CONTENT.text('repair_3_3'),
          'het tijdelijke bericht', CONTENT.text('repair_3_4'),
          CONTENT.text('repair_3_5'), 'de leverinstructie', CONTENT.text('repair_3_6'),
          CONTENT.text('repair_3_7'),
          CONTENT.text('repair_3_8'),
          CONTENT.answers('repair_3'), CONTENT.text('repair_3_9'),
          CONTENT.text('repair_3_10'),
          CONTENT.text('repair_3_11'),
          CONTENT.text('repair_3_12'), reward=economy_amount('quests', 'medium:passage:separate', 'reward')),
))

DESCRIPTIONS = Arc(CONTENT.text('descriptions'), CONTENT.text('descriptions_4'), (
    stage('detail:tag', CONTENT.text('descriptions_1_2'), 'A2', CONTENT.text('descriptions_1_3'),
          'de eerste melding', CONTENT.text('descriptions_1_4'),
          CONTENT.text('descriptions_1_5'), 'de onderhoudskaart',
          CONTENT.text('descriptions_1_6'),
          CONTENT.text('descriptions_1_7'),
          CONTENT.text('descriptions_1_8'), CONTENT.answers('descriptions_1'),
          CONTENT.text('descriptions_1_9'),
          CONTENT.text('descriptions_1_10'),
          CONTENT.text('descriptions_1_11'),
          CONTENT.text('descriptions_1_12'), reward=economy_amount('quests', 'medium:detail:tag', 'reward')),
    stage('detail:question', CONTENT.text('descriptions_2_2'), 'B1', CONTENT.text('descriptions_2_3'),
          'de getuigenmelding', CONTENT.text('descriptions_2_4'),
          CONTENT.text('descriptions_2_5'), 'het vervolgblad', CONTENT.text('descriptions_2_6'),
          CONTENT.text('descriptions_2_7'),
          CONTENT.text('descriptions_2_8'),
          CONTENT.answers('descriptions_2'),
          CONTENT.text('descriptions_2_9'),
          CONTENT.text('descriptions_2_10'),
          CONTENT.text('descriptions_2_11'),
          CONTENT.text('descriptions_2_12'), reward=economy_amount('quests', 'medium:detail:question', 'reward'),
          alternatives=((CONTENT.answers('descriptions_2_alternatives_1_answers'),
                         CONTENT.text('descriptions_alternatives_1_2')),), cls=WitnessInterview),
    stage('detail:match', CONTENT.text('descriptions_3_2'), 'B1', CONTENT.text('descriptions_3_3'),
          'het aankomstregister', CONTENT.text('descriptions_3_4'),
          CONTENT.text('descriptions_3_5'), 'de inventarisopmerking',
          CONTENT.text('descriptions_3_6'),
          CONTENT.text('descriptions_3_7'),
          CONTENT.text('descriptions_3_8'),
          CONTENT.answers('descriptions_3'), CONTENT.text('descriptions_3_9'),
          CONTENT.text('descriptions_3_10'),
          CONTENT.text('descriptions_3_11'),
          CONTENT.text('descriptions_3_12'), reward=economy_amount('quests', 'medium:detail:match', 'reward')),
))

ACCESS = Arc(CONTENT.text('access'), CONTENT.text('access_4'), (
    stage('access:scope', CONTENT.text('access_1_2'), 'A2', CONTENT.text('access_1_3'),
          'het bezoekerspasje', CONTENT.text('access_1_4'),
          CONTENT.text('access_1_5'), 'de twee pijlen',
          CONTENT.text('access_1_6'),
          CONTENT.text('access_1_7'),
          CONTENT.text('access_1_8'),
          CONTENT.answers('access_1'), CONTENT.text('access_1_9'),
          CONTENT.text('access_1_10'),
          CONTENT.text('access_1_11'),
          CONTENT.text('access_1_12'), reward=economy_amount('quests', 'medium:access:scope', 'reward')),
    stage('access:practice', CONTENT.text('access_2_2'), 'B1', CONTENT.text('access_2_3'),
          'het aankomstbericht', CONTENT.text('access_2_4'),
          CONTENT.text('access_2_5'), 'de schriftelijke toestemming',
          CONTENT.text('access_2_6'),
          CONTENT.text('access_2_7'),
          CONTENT.text('access_2_8'),
          CONTENT.answers('access_2'), CONTENT.text('access_2_9'),
          CONTENT.text('access_2_10'),
          CONTENT.text('access_2_11'),
          CONTENT.text('access_2_12'), reward=economy_amount('quests', 'medium:access:practice', 'reward')),
    stage('access:confirmation', CONTENT.text('access_3_2'), 'B2', CONTENT.text('access_3_3'),
          'het begeleidersbericht', CONTENT.text('access_3_4'),
          CONTENT.text('access_3_5'), 'het bericht van de werkplaats',
          CONTENT.text('access_3_6'),
          CONTENT.text('access_3_7'),
          CONTENT.text('access_3_8'),
          CONTENT.answers('access_3'), CONTENT.text('access_3_9'),
          CONTENT.text('access_3_10'),
          CONTENT.text('access_3_11'),
          CONTENT.text('access_3_12'), reward=economy_amount('quests', 'medium:access:confirmation', 'reward')),
))

ARCS = (PORT, NOTICES, REPAIR, DESCRIPTIONS, ACCESS)
