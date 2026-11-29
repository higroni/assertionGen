"""Macedonian legal concepts for bounded FTS expansion and compatible scope checks."""

from collections.abc import Callable
from dataclasses import dataclass
import re

from mk_conflict_rules import normalized_text, provision_quotes


# Prefixes cover inflected forms. Each concept needs all of its term groups in
# the draft before it can add an independent query to the lexical search.
CONCEPTS = (
    ("personal_rectification", (("личн", "профил"), ("исправ", "корек", "усоглас"), ("подато", "адрес", "евиден")),
     (("лични", "личните"), ("податоц",), ("исправ", "неточн"))),
    ("personal_erasure", (("подато",), ("брише", "избриш", "отстран"), ("профил", "контролор", "обработ")),
     (("лични", "личните"), ("податоц",), ("брише", "избриш"))),
    ("information_channel", (("пристап",), ("информаци",), ("усн", "харти", "писмен", "електрон")),
     (("барате",), ("усно",), ("писмено",), ("електронск",))),
    ("information_appeal", (("пристап", "јавен"), ("информаци",), ("жалб", "спор"), ("агенци",)),
     (("барател",), ("жалб",), ("агенци",), ("одбил", "отфрлил"))),
    ("information_fee", (("увид",), ("информаци",), ("надомест", "плаќ", "бесплат")),
     (("увид",), ("информаци",), ("бесплат",))),
    ("judge_recusal", (("иззема",), ("судиј",), ("странк",)),
     (("иззема",), ("судиј",), ("претседател",), ("судот",))),
    ("equitable_award", (("избрани",), ("суд",), ("правич", "справедлив"), ("странк",)),
     (("избрани",), ("суд",), ("справедлив", "правич"), ("овласт",))),
    ("audit_location", (("ревизи", "ревизор"), ("простори", "имот"), ("врши", "далечин")),
     (("ревизи",), ("простори",), ("субјект",), ("завод",))),
    ("craft_suspension", (("запира", "запре"), ("дејност",), ("комор", "занает")),
     (("занает",), ("комор",), ("привремен",), ("запира",))),
    ("craft_resumption", (("регистар",), ("комор",), ("повторно", "продолж", "почнал"), ("извест",)),
     (("централен", "централниот"), ("регистар",), ("комор",), ("продолжува",))),
    ("protected_reporting", (("заштитен", "укажувач"), ("пријав",), ("внатрешн", "усн", "записник")),
     (("заштитен",), ("внатрешн",), ("пријав",), ("записник",))),
    ("external_reporting", (("пријав",), ("укажувач",), ("надворешен", "надворешно", "надворешниот")),
     (("укажувач",), ("надворешн",), ("раководн",), ("пријав",))),
    ("burden_of_proof", (("спор",), ("докаже", "докажува"), ("укажувач",), ("штет", "повред")),
     (("товар",), ("докажува",), ("укажувач",))),
)
STOP_WORDS = frozenset("""
    согласно согласност наведени предвидени потребни предвидува опфатени утврдени утврдува определени
    однесува употребува повеќе односно најдоцна рокот времето години времетраење
    дејност постапка постапката вршење вршењето остварува остварување уредуваат следните
    овој оваа овие други другите истиот истото истите такви страна ставот членот членови
    законот законите република македонија северна службен весник единствен
    барањето барањата денот поднесување поднесувањето информациите податоците
    """.split())


def has_groups(words, groups):
    return all(any(word.startswith(group) for word in words) for group in groups)


def legal_concepts(text):
    words = normalized_text(text).split()
    return [name for name, trigger, _ in CONCEPTS if has_groups(words, trigger)]


def prefix_query(groups):
    return " AND ".join(
        "(" + " OR ".join(f'"{prefix}"*' for prefix in group) + ")" for group in groups
    )


def concept_queries(text):
    names = set(legal_concepts(text))
    return [prefix_query(query) for name, _, query in CONCEPTS if name in names]


AUDIT = re.compile(r"\b(?:субјектот на ревизија|ревизорск\w+ тело|државн\w+ завод за ревизија)\b")
STATE_AUDIT = re.compile(r"\bдржавн\w+ завод за ревизија\b")
INTERNAL_AUDIT = re.compile(r"\bвнатрешн\w+ (?:проверк\w*|ревизи\w*)\b")
IPA_AUDIT = re.compile(r"\b(?:претпристапна помош|ипа)\b")


def audit_scope(text):
    words = normalized_text(text)
    matches = [
        scope for scope, pattern in (("state", STATE_AUDIT), ("internal", INTERNAL_AUDIT), ("ipa", IPA_AUDIT))
        if pattern.search(words)
    ]
    return matches[0] if len(matches) == 1 else None


def disjoint_audit_scope(proposal, reference, clause):
    if not AUDIT.search(normalized_text(clause)):
        return False
    left, right = audit_scope(proposal), audit_scope(reference)
    return left is not None and right is not None and left != right


@dataclass(frozen=True)
class Contrast:
    concept: str
    kind: str
    source_scope: str
    draft: str
    reference: str
    draft_scope: str = ""
    anchor_terms: tuple[str, ...] = ()
    compare: Callable[[re.Match, re.Match], bool] | None = None


COUNT_WORDS = dict(zip(
    "еден два три четири пет шест седум осум девет десет единаесет дванаесет тринаесет "
    "четиринаесет петнаесет шеснаесет седумнаесет осумнаесет деветнаесет дваесет".split(),
    range(1, 21),
))
COUNT = r"(?:[0-9]+|" + "|".join(COUNT_WORDS) + r")"


def count_value(value):
    return int(value) if value.isdecimal() else COUNT_WORDS[value]


def below_minimum(draft, reference):
    return count_value(draft["quantity"]) < count_value(reference["quantity"])


def small_municipality_below_minimum(draft, reference):
    return int(draft["population"]) < int(reference["population"]) and below_minimum(draft, reference)


def contrast_text(rule, quote):
    if rule.compare is not None:
        quote = re.sub(r"(?<=\d)\.(?=\d{3}(?:\D|$))", "", quote)
    return normalized_text(quote)


PUBLIC_INFORMATION = r"\bслободен пристап до информации\b"
CONTRASTS = (
    Contrast("information_fee", "contradictory_requirement", PUBLIC_INFORMATION,
             r"\bувид\w* во\b[^.]{0,90}\bинформаци\w*\b[^.]{0,95}(?<!не )\b(?:плаќа|наплаќа)\w*\b[^.]{0,45}\bнадомест\w*\b",
             r"\bувид\w* во\b[^.]{0,48}\bинформаци\w+\s+е бесплат\w+\b"),
    Contrast("information_channel", "contradictory_permission", PUBLIC_INFORMATION,
             r"\bбарањ\w* за пристап до информаци\w* од јавен карактер\b[^.]{0,40}(?<!не )\b(?:може да се поднесе|се поднесува) само преку\b",
             r"\bпристап\w* до информаци\w+\b[^.]{0,32}\b(?:бара|поднесе) усно\b[^.]{0,32}\bписмено\b"),
    Contrast("information_appeal", "contradictory_permission", PUBLIC_INFORMATION,
             r"\bне (?:е дозволена|може да се поднесе) жалба до агенци\w+\b",
             r"\b(?:одбил|отфрлил)\b[^.]{0,70}\bима право на жалба\b[^.]{0,105}\bдо агенци\w+\b"),
    Contrast("equitable_award", "contradictory_requirement", r"\bпарничн\w+ постапк\w*",
             r"\bизбрани\w* суд\b[^.]{0,60}(?<!не )\bможе да\b[^.]{0,88}\b(?:правич\w+|справедлив\w+)\b[^.]{0,42}\bстранк\w+ не му дале овласт\w+",
             r"\bизбрани\w* суд\b[^.]{0,66}\bпо справедлив\w+\b[^.]{0,20}\bсамо ако странк\w+ му дале (?:такво )?овласт\w+"),
    Contrast("judge_recusal", "conflicting_jurisdiction", r"\bпарничн\w+ постапк\w*",
             r"\bиззема\w+ на судија\w*\b[^.]{0,90}\bодлук\w+ ја донесува раководител\w+ на судск\w+ писарниц\w*",
             r"\bиззема\w+ на судија\b[^.]{0,45}\bодлучува претседателот на судот\b"),
    Contrast("audit_location", "contradictory_permission", r"\bза државна(?:та)? ревизија\b",
             r"\bна државн\w+ ревизор\w* не им се дозволува\b[^.]{0,48}\bревизи\w+\s+во службен\w+ простори\w+",
             r"\bревизи\w+\s+се вршат во службен\w+ простори\w+\s+и имот\w* на субјект\w+\b"),
    Contrast("protected_reporting", "contradictory_permission", r"\bза заштита на укажувачи\b",
             r"\bзаштитено внатрешно пријавување\b[^.]{0,46}\bсамо со писмен\w+",
             r"\bзаштитено внатрешно(?:то)? пријавување\b[^.]{0,57}\bусно на записник или во писмена форма\b"),
    Contrast("library_profit", "contradictory_requirement", r"^закон за библиотеките$",
             r"\bбиблиотек\w*\b.{0,100}\bработи како профитна установа\b",
             r"\bбиблиотек\w* е непрофитна установа\b",
             anchor_terms=("библиотек", "непрофитна", "установа")),
    Contrast("library_registration", "conflicting_exception", r"^закон за библиотеките$",
             r"\bможе да врши библиотечна дејност\b.{0,85}\bбез регистрација\b",
             r"\bбиблиотечна дејност можат да вршат и други правни лица доколку се регистриран\w*\b",
             anchor_terms=("библиотечна", "регистриран", "правни")),
    Contrast("library_founder", "conflicting_jurisdiction", r"^закон за библиотеките$",
             r"\bодлук\w* за основање локална библиотека\b.{0,60}\bсамостојно градоначалник\w*\b.{0,45}\bбез одлучување на совет\w*\b",
             r"\bсовет\w* на општин\w*\b.{0,110}\bдонесува одлука за основање на локална библиотека\b",
             anchor_terms=("библиотека", "основање", "совет")),
    Contrast("assembly_notice", "contradictory_requirement", r"^закон за јавните собири$",
             r"\bизвестувањето до министерството за внатрешни работи е задолжително за секој (?:јавен собир|форум)\b",
             r"\bорганизатор\w* на јавниот собир може да го извести министерството за внатрешни работи\b",
             draft_scope=r"\bјавн\w* собир\w*\b",
             anchor_terms=("организатор", "собир", "извести")),
    Contrast("assembly_foreign_approval", "conflicting_exception", r"^закон за јавните собири$",
             r"\bстранск\w* организатор\w* може да одржи\b.{0,80}\bбез (?:да прибави )?одобрение од министерството за внатрешни работи\b",
             r"\bстранците можат да свикуваат и одржуваат јавен собир под услови\b.{0,75}\bодобрение\b.{0,80}\bминистерството за внатрешни работи\b",
             draft_scope=r"\bјавн\w* собир\w*\b",
             anchor_terms=("странците", "собир", "одобрение")),
    Contrast("whistleblower_identity", "conflicting_exception", r"^закон за заштита на укажувачи$",
             r"^(?!.*\bсо (?:писмена )?согласност\b).*?(?<!не )\b(?:доставува|открива) (?:името|идентитетот) на укажувач\w*\b.{0,75}\b(?:без судска одлука|не приложил судска одлука)\b",
             r"\bсе забранува откривање\b.{0,75}\bидентитет на укажувач\w* освен кога тоа се бара со судска одлука\b",
             anchor_terms=("укажувач", "идентитет", "откривање")),
    Contrast("whistleblower_remedy", "contradictory_permission", r"^закон за заштита на укажувачи$",
             r"\b(?:користеле линијата|поради заштитено пријавување|за укажувач\w*)\b.{0,90}(?<!не )\bсе исклучува судска заштита поради штетн\w* дејств\w*\b",
             r"\bукажувач\w* има право на судска заштита пред надлежен суд\b",
             draft_scope=r"\b(?:укажувач\w*|заштитен\w* внатрешн\w* пријав\w*)\b",
             anchor_terms=("укажувач", "судска", "заштита")),
    Contrast("identity_card_issuer", "conflicting_jurisdiction", r"^закон за личната карта$",
             r"\bопштин\w* во свое име ја издава личната карта\b.{0,52}\bединствен издавач\b",
             r"\bличната карта ја издава министерството за внатрешни работи\b",
             anchor_terms=("личната", "карта", "издава")),
    Contrast("tobacco_warning", "contradictory_requirement", r"^закон за заштита од пушењето$",
             r"(?<!не )\bја заменува печатен\w* порака за штетноста на пушењето на пакувањето со код\b",
             r"\bпроизводител\w* на цигарите е должен на опаковката да отпечати порака на предупредување\b",
             anchor_terms=("цигарите", "опаковката", "отпечати")),
    Contrast("information_applicant", "conflicting_exception", PUBLIC_INFORMATION,
             r"\bза слободен пристап може да поднесе само физичко лице\b",
             r"\bслободен пристап до информации имаат сите правни и физички лица\b",
             draft_scope=PUBLIC_INFORMATION,
             anchor_terms=("слободен", "пристап", "физички", "правни")),
    Contrast("information_public_list", "contradictory_obligation", PUBLIC_INFORMATION,
             r"\bлистата на информации се води само за внатрешна употреба\b",
             r"\bсе должни\b.{0,70}\bлистата на информации\b.{0,120}\bда ги објавуваат на начин достапен за јавноста\b",
             draft_scope=PUBLIC_INFORMATION,
             anchor_terms=("листата", "информации", "објавуваат")),
    Contrast("information_liaison", "conflicting_exception", PUBLIC_INFORMATION,
             r"\bослободен\w* од обврската да определи службено лице за посредување со информации\b",
             r"\bсекој имател на информации за посредување определува едно или повеќе службени лица\b",
             draft_scope=PUBLIC_INFORMATION,
             anchor_terms=("посредување", "определува", "службени")),
    Contrast("retail_tobacco_age", "conflicting_exception", r"^закон за заштита од пушењето$",
             rf"\bво малопродажба\b.{{0,60}}(?<!не )\bможе да му продаде цигари\b"
             rf".{{0,75}}\bсо наполнети (?P<quantity>{COUNT}) години\b.{{0,55}}\bсогласност од родител\b",
             rf"\bсе забранува продажба на цигари\b.{{0,45}}\bпомлади од (?P<quantity>{COUNT}) години во прометот на мало\b",
             anchor_terms=("забранува", "цигари", "помлади"), compare=below_minimum),
    Contrast("fire_unit_staffing", "contradictory_requirement", r"^закон за пожарникарството$",
             rf"\bво општина со (?P<population>[0-9]+) жители единицата од член 5 став 3 од законот за пожарникарството"
             rf" може да работи со вкупно (?P<quantity>{COUNT}) пожарникари\b",
             rf"\bминималниот број на пожарникари во противпожарните единици од членот 5 ставови 3 и 4"
             rf".{{0,90}}\bво општините до (?P<population>[0-9]+) жители (?P<quantity>{COUNT}) пожарникари\b",
             anchor_terms=("минималниот", "пожарникари", "жители"), compare=small_municipality_below_minimum),
)


def draft_contrasts(body, scope=""):
    concepts = legal_concepts(body)
    scope = normalized_text(scope + " " + body)
    for rule in CONTRASTS:
        if not rule.anchor_terms and rule.concept not in concepts:
            continue
        if rule.draft_scope and not re.search(rule.draft_scope, scope):
            continue
        for quote in provision_quotes(body):
            if re.search(rule.draft, contrast_text(rule, quote)):
                yield rule, quote
                break


def matching_reference(rule, title, body, proposal):
    if not re.search(rule.source_scope, normalized_text(title)):
        return None
    draft_match = re.search(rule.draft, contrast_text(rule, proposal)) if rule.compare else None
    for quote in provision_quotes(body):
        match = re.search(rule.reference, contrast_text(rule, quote))
        if match and (rule.compare is None or (draft_match and rule.compare(draft_match, match))):
            return quote
    return None
