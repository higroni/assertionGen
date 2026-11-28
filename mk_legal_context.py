"""Macedonian legal concepts for bounded FTS expansion and compatible scope checks."""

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
)


def draft_contrasts(body):
    concepts = legal_concepts(body)
    for rule in CONTRASTS:
        if rule.concept not in concepts:
            continue
        for quote in provision_quotes(body):
            if re.search(rule.draft, normalized_text(quote)):
                yield rule, quote
                break


def matching_reference(rule, title, body):
    if re.search(rule.source_scope, normalized_text(title)):
        return next(
            (quote for quote in provision_quotes(body) if re.search(rule.reference, normalized_text(quote))),
            None,
        )
    return None
