"""Rule-based European Portuguese to Mirandese.

The rules follow the Convenção Ortográfica da Língua Mirandesa (1999) in the spelling of its 2000 Adenda, which
writes ie, uo and ye without the circumflex. A comment that names "Convenção p. 24" points to that PDF page. A
comment that names "corpus" marks a form taken from the Mirandese side of the train split of the OPUS wikimedia
pairs, the Wikipedia articles that editors translated from Portuguese, with its count there.

Words the rules cannot derive from the Portuguese spelling, such as the ie and uo diphthongs (terra > tierra) or
the kept Latin -n- (lua > lhuna), come from data/lexicon.tsv. scripts/learn_lexicon.py writes that file from every
parallel pair in gold/, and only for words where the rules give a different form.

    echo "O livro do meu pai está na mesa." | pt2mirandese
"""
import csv
import re
import sys
import unicodedata
from difflib import SequenceMatcher
from importlib import resources

# Closed classes from the Convenção tables. Articles, Convenção p. 23; un, ũa, p. 19 and 24, written ua as the
# Convenção allows (p. 19) and as the corpus writes it (ua 993, ũa 2).
CLOSED = {
    "o": "l", "a": "la", "os": "ls", "as": "las", "um": "un", "uma": "ua", "uns": "uns", "umas": "uas",
    # Contractions, Convenção p. 24-25.
    "ao": "al", "aos": "als", "à": "a la", "às": "a las", "do": "de l", "da": "de la", "dos": "de ls",
    "das": "de las", "no": "ne l", "na": "na", "nos": "ne ls", "nas": "nas", "pelo": "pul", "pela": "pula",
    "pelos": "puls", "pelas": "pulas", "num": "nun", "numa": "nua", "nuns": "nuns", "numas": "nuas", "dum": "dun",
    "duma": "dua", "duns": "duns", "dumas": "duas",
    # Personal pronouns, Convenção p. 25-26.
    "eu": "you", "ele": "el", "ela": "eilha", "eles": "eilhes", "elas": "eilhas", "vós": "bós", "lhe": "le",
    "lhes": "les", "mim": "mi", "comigo": "cumigo", "contigo": "cuntigo",
    # consigo > cunsigo, corpus (2); the Convenção p. 26 table gives cun el for the 3rd person.
    "consigo": "cunsigo",
    "dele": "del", "dela": "deilha", "deles": "deilhes", "delas": "deilhas",
    # Possessives, Convenção p. 27.
    "meu": "miu", "minha": "mie", "meus": "mius", "minhas": "mies", "teu": "tou", "tua": "tue", "teus": "tous",
    "tuas": "tues", "seu": "sou", "sua": "sue", "seus": "sous", "suas": "sues", "nosso": "nuosso",
    "nossa": "nuossa", "nossos": "nuossos", "nossas": "nuossas", "vosso": "buosso", "vossa": "buossa",
    # Demonstratives, Convenção p. 27.
    "aquele": "aquel", "aquela": "aqueilha", "aqueles": "aqueilhes", "aquelas": "aqueilhas", "aquilo": "aquilho",
    "este": "este", "esta": "esta", "estes": "estes", "estas": "estas", "esse": "esse", "essa": "essa",
    "esses": "esses", "essas": "essas",
    # isto, isso > esto, esso, corpus (esto 31, esso 58; isto 0, isso 1).
    "isto": "esto", "isso": "esso",
    "daquele": "d'aquel", "daquela": "d'aqueilha", "naquele": "naquel", "naquela": "naqueilha",
    # a + demonstrative stays apart: only de and an/ne fuse with it, Sendim grammar, pornomes 3.1-3.3.
    "àquele": "a aquel", "àquela": "a aqueilha", "àqueles": "a aqueilhes", "àquelas": "a aqueilhas",
    "àquilo": "a aquilho",
    # Indefinites and interrogatives, Convenção p. 28.
    "algum": "algun", "alguma": "algua", "nenhum": "ningun", "nenhuma": "ningua", "alguém": "alguien",
    "ninguém": "naide", "quem": "quien", "quais": "quales", "tudo": "todo", "certo": "cierto",
    "certa": "cierta",
    # mais, Convenção p. 28 (más / mais); corpus: mais 548, más 5.
    "mais": "mais",
    # Conjunctions, Convenção p. 28; ou > ó, corpus (ó 358, ou 13).
    "e": "i", "nem": "nin", "pois": "puis", "ou": "ó",
    # Prepositions, Convenção p. 24; com > cun, corpus (cun 590, com 54). desde > zde, corpus (zde 84, dende 12,
    # desde 0); the Convenção p. 24 prints dende and desde.
    "em": "an", "com": "cun", "entre": "antre", "sobre": "subre", "sem": "sin", "desde": "zde",
    # Adverbs, Convenção p. 29-30; não > nun, p. 29.
    "não": "nun", "aqui": "eiqui", "ali": "eilhi", "lá": "alhá", "onde": "adonde", "dentro": "drento",
    "fora": "fuora", "então": "anton", "hoje": "hoije", "ainda": "inda", "logo": "lhougo", "amanhã": "manhana",
    "ontem": "onte", "sempre": "siempre", "já": "yá", "também": "tamien", "assim": "assi", "bem": "bien",
    "depois": "depuis", "muito": "mui", "como": "cumo",
    # além > para alhá, apenas > solo, corpus (para alhá 88, solo 167). após > apuis, Convenção p. 24 (essential
    # prepositions, with the locution apuis de).
    "após": "apuis", "além": "para alhá", "apenas": "solo",
    # até: Convenção p. 24 prints "até/ anté"; até is the form of native texts (La Fala Screbida 16 to 5).
    "até": "até",
    # lenha > lheinha, Vasconcellos 1900 §166 p. 324 (ligna > lheinha) and Ferreira 2004 p. 28 (la lheinha).
    # anticorpos > anticuorpos, La Fala Screbida 2024. sapatinho > çapatico, La Fala Screbida 2024, with the -ico
    # diminutive of Vasconcellos p. 332 b).
    "lenha": "lheinha", "anticorpos": "anticuorpos", "sapatinho": "çapatico", "sapatinhos": "çapaticos",
    # é > ye, Convenção p. 18, in the Adenda spelling.
    "é": "ye",
    # The tables of ser, star, tener and ir, Convenção p. 34-35 and 46.
    "sou": "sou", "és": "sós", "são": "son", "somos": "somos", "foi": "fui", "foram": "fúrun", "eram": "éran",
    "estou": "stou", "estás": "stás", "está": "stá", "estamos": "stamos", "estão": "stan", "estar": "star",
    "estava": "staba", "estavam": "stában", "esteve": "stubo",
    "ter": "tener", "tenho": "tengo", "tens": "tenes", "tem": "ten", "temos": "tenemos", "têm": "ténen",
    "tinha": "tenie", "tinham": "tenien", "teria": "tenerie", "teriam": "tenerien", "teve": "tubo",
    "tendo": "tenendo", "tido": "tenido",
    "vou": "bou", "vais": "bás", "vai": "bai", "vamos": "bamos", "vão": "ban", "há": "hai",
    # poder has no table in the Convenção; pode > puode, corpus (77).
    "pode": "puode", "podem": "puoden",
    # Present tense of the irregular verbs fazer, dezir, ber, benir, querer and saber, Convenção p. 37-50.
    "faço": "fago", "faz": "faç", "fazem": "fázen", "digo": "digo", "diz": "diç", "dizem": "dízen",
    "vejo": "beio", "vês": "bés", "vê": "bei", "veem": "béien", "vêem": "béien", "venho": "bengo", "vens": "benes",
    "vem": "ben", "vêm": "bénen", "vir": "benir", "quero": "quiero", "queres": "quieres", "quer": "quier",
    "querem": "quieren", "sabem": "sáben",
    # Weekdays, Convenção p. 55, which prints Deimingo / Demingo.
    "domingo": "demingo",
    # Numerals, Convenção p. 55.
    "dois": "dous", "duas": "dues", "três": "trés", "sete": "siete", "oito": "uito", "nove": "nuobe",
    "dez": "dieç", "cem": "cien",
}
# A Portuguese word that a contraction or a preposition turns into two words, and the article it ends in.
# de um > dun and em um > nun, Convenção p. 25.
ARTICLE_AFTER = {"com": {"o": "cul", "a": "cula", "os": "culs", "as": "culas"},
                 "para": {"o": "pa l", "a": "pa la", "os": "pa ls", "as": "pa las"},
                 "de": {"um": "dun", "uma": "dua", "uns": "duns", "umas": "duas"},
                 "em": {"um": "nun", "uma": "nua", "uns": "nuns", "umas": "nuas"}}
# Portuguese a is the article la, but stays the preposition a before an infinitive, a numeral or a pronoun:
# ampeçou a screbir, a 3 de Maio, a el. Corpus counts of the preposition a: before an infinitive 411, before a
# number 40, before a pronoun or determiner 140. A feminine possessive takes the article: la sue (195), a sue (0).
PREP_A_BEFORE = {"um", "uma", "uns", "umas", "ele", "ela", "eles", "elas", "este", "esta", "estes", "estas", "esse",
                 "essa", "esses", "essas", "isso", "isto", "todos", "todas", "outros", "outras", "cada", "partir",
                 "respeito", "mim", "ti", "si", "nós", "vós", "você", "vocês", "quem", "qual", "quais", "seu", "seus",
                 "meu", "nosso", "pé", "cavalo", "fim", "menos", "pouco"}
NOUN_IN_R = {"mulher", "colher"}
# Words after which Portuguese puts an object pronoun before the verb. nos after them is the pronoun only when the
# next word is a lowercase word that does not end in -os or -as, as a verb form does: já nos anos is a contraction.
BEFORE_CLITIC = {"não", "que", "se", "também", "já", "nunca", "quem", "onde", "quando", "porque", "ainda",
                 "sempre", "nem", "lhe", "eles", "elas", "nós"}
INFINITIVE = re.compile(r"(ar|er|ir|ôr)(-\w+)?$")
# Object pronouns after a hyphen, Convenção p. 22 and 25; an indirect and a direct pronoun stay apart, Convenção
# p. 26: dá-me-lo, mos-lo, bos-lo.
ENCLITIC = {"mo": "me-lo", "ma": "me-la", "mos": "me-los", "mas": "me-las", "to": "te-lo", "ta": "te-la",
            "lho": "le-lo", "lha": "le-la", "lhos": "le-los", "lhas": "le-las", "no": "mos", "vo": "bos",
            "o": "lo", "a": "la", "os": "los", "as": "las", "lhe": "le", "lhes": "les", "nos": "mos", "vos": "bos",
            "me": "me", "te": "te", "se": "se", "lo": "lo", "la": "la", "los": "los", "las": "las"}
# A verb before -lo, -la, -los, -las is an infinitive that lost its r (vê-la, dá-lo), Convenção p. 20: perdé-lo.
INFINITIVE_CLITIC = {"lo", "la", "los", "las"}
# Endings, longest first. Each is (Portuguese, Mirandese).
ENDINGS = [
    ("arão", "aran"), ("erão", "eran"), ("irão", "iran"),                     # Convenção p. 31: cantaran
    ("ções", "çones"), ("ção", "çon"), ("ões", "ones"), ("ão", "on"),          # Convenção p. 19: coraçon
    ("agens", "aiges"), ("agem", "aige"),                                     # Wiktionary: aragem > araige
    ("áveis", "ables"), ("íveis", "ibles"), ("ável", "able"), ("ível", "ible"),  # corpus: ampossible
    ("ais", "ales"), ("éis", "eles"), ("óis", "oles"),                        # corpus: profissionales
    ("ês", "és"),                                                             # corpus: anglés, mirandés
    ("aram", "órun"), ("eram", "írun"), ("iram", "írun"),                     # Convenção p. 31-33
    # Convenção p. 31-33 model verbs: canteste, cantáren, comisse, comíssen, partíren. The corpus agrees or has no
    # form; where it disagrees (-ássen, -iemos, -emos for -ámos) the rules keep the Portuguese ending.
    ("aste", "este"), ("áreis", "árades"), ("ásseis", "ássedes"),
    ("arem", "áren"), ("erem", "íren"), ("irem", "íren"),
    ("êssemos", "íssemos"), ("êsseis", "íssedes"), ("ísseis", "íssedes"),
    ("essem", "íssen"), ("issem", "íssen"), ("esses", "isses"), ("esse", "isse"),
    ("êramos", "íramos"), ("êreis", "írades"), ("íreis", "írades"),
    ("ias", "ies"), ("iam", "ien"), ("ia", "ie"),                             # Convenção p. 20 and 32: die, comie
]
# Preterite 3sg -eu > -iu, Convenção p. 32: comiu. The corpus writes nouns the same way: dius, judius, caldiu.
VERB_EU = re.compile(r"[^aeiou]eu$")
NUCLEUS = re.compile(r"[aeiouáéíóúâêôãõàü]+")
ACCENT = re.compile(r"[áéíóúâêôãõ]")
STRESS_MARK = re.compile("[áéíóúâêô]")
TILDE = re.compile("[ãõ]")


def _stress(w: str) -> int:
    """The index of the stressed vowel group of a Portuguese word, by the written accent or the default rule."""
    groups = [m.group() for m in NUCLEUS.finditer(w)]
    for i, g in enumerate(groups):
        if STRESS_MARK.search(g):
            return i
    for i, g in enumerate(groups):
        if TILDE.search(g):
            return i
    if len(groups) > 1 and re.search(r"([aeo]s?|[ae]m|ens)$", w):
        return len(groups) - 2
    return len(groups) - 1


def _rows(name) -> list:
    with (resources.files(__package__) / "data" / name).open(encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def _load(name) -> dict:
    return {r["pt"]: r["mwl"] for r in _rows(name)}


# The corpus list wins over the dictionaries: it records the form the translators of running text chose. The
# Lhenguabase, which reviews entries imported from Wiktionary, wins over Wiktionary.
LEXICON = _load("wiktionary.tsv") | _load("lhenguabase.tsv") | _load("lexicon.tsv")
# A word the Convenção prints wins over both (scripts/build_convencao.py).
CONVENCAO = _load("convencao.tsv")

# Initial l before a vowel is lh- in the traditional vocabulary and l- in neologisms and loanwords, Convenção
# p. 15. Writers mix the two in both kinds of word, so the words that take lh- come from curated sources
# (data/lh.tsv, scripts/build_lh.py), with their plurals and, for -ar verbs, their conjugated forms.
LH = {r["mwl"] for r in _rows("lh.tsv")}
LH |= {w + s for w in LH for s in ("s", "es")}
# A verb stem has a letter after lh-: lhar (lar) is a noun.
LH_VERB = re.compile("(?:" + "|".join(sorted(w[:-2] for w in LH if w.endswith("ar") and len(w) > 4)) + r")"
                     r"(?:ar|o|as|a|amos|ais|an|ei|aste|ou|ámos|astes|órun|aba|abas|ábamos|ábades|ában|ando|ado|ada"
                     r"|ados|adas|arie|aries|arien|arei|arás|ará|aremos|areis|aran|e|es|emos|en|ira|iras|ásse|ássen)")


# Corrections from a native speaker win over every other source (data/native.tsv). A verb row gives the Mirandese
# stem of every form: brincar > gaiar, brincavam > gaiában.
_native = _rows("native.tsv")
NATIVE = {r["pt"]: r["mwl"] for r in _native if r["kind"] == "word"}
PT_AR = re.compile(r"ar|o|as|a|amos|ais|am|aste|ou|ámos|astes|aram|ava|avas|ávamos|áveis|avam|ando|ado|ada|ados"
                   r"|adas|aria|arias|aríamos|aríeis|ariam|arei|arás|ará|aremos|areis|arão|ara|aras|áramos|áreis"
                   r"|asse|asses|ássemos|ásseis|assem|armos|ardes|arem")
# Before e the stem changes its spelling: brinc- > brinqu- (brinquei), carreg- > carregu-, começ- > comec-.
PT_AR_FRONT = re.compile(r"ei|e|es|emos|eis|em")
PT_ER = re.compile(r"er|es|e|emos|eis|em|ia|ias|íamos|íeis|iam|i|este|eu|estes|eram|era|eras|êramos|êreis|erei|erás"
                   r"|erá|eremos|ereis|erão|esse|esses|êssemos|êsseis|essem|eres|ermos|erdes|erem|eria|erias|eríamos"
                   r"|eríeis|eriam|endo|ido|ida|idos|idas")
PT_IR = re.compile(r"ir|es|e|imos|is|em|ia|ias|íamos|íeis|iam|i|iste|iu|istes|iram|ira|iras|íramos|íreis|irei|irás"
                   r"|irá|iremos|ireis|irão|isse|isses|íssemos|ísseis|issem|ires|irmos|irdes|irem|iria|irias|iríamos"
                   r"|iríeis|iriam|indo|ido|ida|idos|idas")
# Before a or o the stem of an -er or -ir verb changes its spelling: conhec- > conheç- (conheço), proteg- > protej-.
PT_BACK = re.compile(r"o|a|as|amos|ais|am")


def _front(stem: str) -> str:
    return stem[:-1] + {"c": "qu", "g": "gu", "ç": "c"}.get(stem[-1], stem[-1])


def _back(stem: str) -> str:
    return stem[:-1] + {"c": "ç", "g": "j"}.get(stem[-1], stem[-1])


CONJUGATIONS = {"ar": ((PT_AR, str), (PT_AR_FRONT, _front)), "er": ((PT_ER, str), (PT_BACK, _back)),
                "ir": ((PT_IR, str), (PT_BACK, _back))}


def _verb_table(pairs) -> dict:
    """Map each spelling of a Portuguese verb stem to its Mirandese stem and the endings that follow it."""
    table = {}
    for pt, mwl in pairs:
        for endings, spell in CONJUGATIONS[pt[-2:]]:
            table.setdefault(spell(pt[:-2]), []).append((spell(mwl[:-2]), endings))
    return table


def _conjugate(w: str, table: dict) -> str:
    for k in range(len(w) - 1, 1, -1):
        for mwl, endings in table.get(w[:k], ()):
            if endings.fullmatch(w[k:]):
                return rules(mwl + w[k:])
    return ""


NATIVE_VERB = _verb_table((r["pt"], r["mwl"]) for r in _native if r["kind"] == "verb")


# Given names, which take no article in Mirandese: falei cun Virgílio (scripts/build_names.py).
NAMES = set((resources.files(__package__) / "data" / "names.txt").read_text(encoding="utf-8").split())
# An article before a name stays when the name is the subject: se la Marie chegou (Guedes de Oliveira & Fernández
# Rei, Isogloss 12(1)/8, p. 12). After a verb of giving or saying the name is the object, and the preposition a stays
# bare: cumprei a Antonho Grigúiro la caſa (Vasconcellos 1901, II p. 41). A preposition with an article keeps the
# preposition alone.
BEFORE_NAME = {"o": "l", "a": "la", "do": "de l", "da": "de la", "no": "an", "na": "an", "ao": "a", "à": "a", "pelo": "por",
               "pela": "por"}

# Capitalised common words, which the proper-name rule leaves to the word list and the rules
# (scripts/build_common.py).
COMMON = set((resources.files(__package__) / "data" / "common.txt").read_text(encoding="utf-8").split())


_AR = "ar|o|as|a|amos|am|ei|aste|ou|aram|ava|avas|ávamos|avam|ando|ado|e|es|em|emos|arei|ará|arão"
_ER = "er|o|es|e|emos|em|i|este|eu|eram|ia|ias|íamos|iam|endo|ido|erei|erá"
_IR = "ir|es|e|imos|em|i|iste|iu|iram|ia|ias|íamos|iam|indo|ido|irei|irá|a|as|amos|am|o"
# Verbs that take the person as an indirect object, in every person and tense the endings cover. The stems of
# dar and dizer are irregular and listed whole.
GIVING = re.compile(
    r"d(?:ar|ou|ei|eu|este|emos|eram|á|ás|amos|ão|ava|avas|ávamos|avam|ando|ado|arei|ará|arão|ê|ês|em|iz|izer|izes"
    r"|izemos|izem|isse|isseste|issemos|isseram|izia|izias|iziam|izendo|ito|irei|irá|irão|iga|igo|igas)"
    r"|(?:pergunt|mostr|envi|compr|cont|ensin|entreg|empr?est|explic|telefon|mand|devolv|pag|pagu|cant)(?:" + _AR + ")"
    r"|(?:vend|respond|ofere[cç]|escrev|trag)(?:" + _ER + ")"
    r"|(?:ped|pe[cç])(?:" + _IR + ")"
    r"|trouxe")
# A word between the verb and the name that shows another clause.
CLAUSE_BREAK = {"que", "e", "quando", "se", "porque", "mas", "onde", "como", "ou", "quem", "enquanto"}
# Feminine given names that do not end in -a.
FEMININE = {"Beatriz", "Inês", "Isabel", "Raquel", "Carmen", "Mercedes", "Luz", "Ester", "Lurdes", "Dolores"}


# Names of countries, municipalities and large cities, Wikidata CC0 (scripts/build_places.py).
PLACES = dict(l.split("\t") for l in (resources.files(__package__) / "data" / "places.txt").read_text(encoding="utf-8").split("\n")
              if l and not l.startswith("#"))


def _object_of_giving(tokens, i):
    """True when a verb of giving or saying stands up to four words before i in the same clause."""
    seen = 0
    for t in reversed(tokens[:i]):
        if t.isspace():
            continue
        if not WORD.fullmatch(t) or t.lower() in CLAUSE_BREAK:
            return False
        if GIVING.fullmatch(t.lower()):
            return True
        seen += 1
        if seen == 4:
            return False
    return False


def _lh(w: str) -> str:
    if re.match(r"l[aeiouáéíóú]", w) and ("lh" + w[1:] in LH or LH_VERB.fullmatch("lh" + w[1:])):
        return "lh" + w[1:]
    return w


# The spelling rules of rules(), each (pattern, replacement), applied in order.
SPELLING = [(re.compile(p), r) for p, r in [
    # -mento > -miento, the ie diphthong of a stressed open e that the Convenção p. 18 states; corpus: sentimientos.
    (r"mento(s?)$", r"miento\1"),
    # The c of ct and cç is not written: dialeto, açon. Corpus: 149 rows.
    (r"c(?=[tç])", ""),
    # x before a consonant > s: testo, spressar. Initial ex before a vowel > eis: eisiste. Corpus: 411 rows.
    (r"^ex(?=[^aeiouáéíóúâêô])", "s"),
    (r"^ex(?=[aeiouáéíóúâêô])", "eis"),
    (r"x(?=[^aeiouáéíóúâêôh])", "s"),
    # Initial es + consonant > s, Convenção p. 16-17 and 34: scalada, star; his + consonant too: stória (323 rows).
    (r"^(?:h?e|hi)s(?=[bcdfgjlmnpqrtvz])", "s"),
    # Initial des-, dis- before a voiceless consonant > ç, Convenção p. 13: çcalçar, çtapar; corpus: çcubriu.
    (r"^d[ei]s(?=[cpqt])", "ç"),
    # Initial en-, em-, in-, im- before a consonant > an-, am-, Convenção p. 36 note 38: anchir.
    (r"^[ei]([nm])(?=[bcdfgjlmnpqrstvz])", r"a\1"),
]]
# Only when the first syllable is unstressed.
PRETONIC = [(re.compile(p), r) for p, r in [
    # Pretonic con-, com- > cun-, cum-, Convenção p. 19: cumbidado; cons + consonant > cus: custituen.
    (r"^cons(?=[^aeiouáéíóúâêô])", "cus"),
    (r"^co([nm])(?=[^aeiouáéíóúâêôh])", r"cu\1"),
    # A pretonic initial e, i, o or u before one consonant takes the glide: eidade, eiditor, ourige, outelizado.
    # Corpus: 1,980 rows.
    (r"^[ei](?=[bcdfgjlprtv][aeiouáéíóúâêô])", "ei"),
    (r"^[ou](?=[bcdfgjlmnprtv][aeiouáéíóúâêô]|[bcp][lrst])", "ou"),
]]
SPELLING_LATE = [(re.compile(p), r) for p, r in [
    # Initial au- > ou-: outor, outoridade. Corpus: 325 rows.
    (r"^au", "ou"),
    (r"^trans", "tras"),
    # -ário > -airo: comentairos, secretairo. Corpus: 298 rows.
    (r"ário(s?)$", r"airo\1"),
]]
ACUTE_ONLY = str.maketrans("âêô", "áéó")
ENDING_SPELLING = [(re.compile(p), r) for p, r in [
    # Final -z > -ç, Convenção p. 13 and 17: paç.
    (r"z$", "ç"),
    # The 3rd plural imperfect -avam is stressed on its first syllable, Convenção p. 31: cantában. Corpus: -ában
    # 3,014 times against 53.
    # A stem with no vowel (gravam, travam) is a present tense of a verb in -avar: graban.
    (r"([aeiouáéíóúâêôãõ][^aeiouáéíóúâêôãõ]*)avam$", r"\1ávam"),
    # A final nasal is written n, Convenção p. 19.
    (r"(?<=[aeiou])m$", "n"),
]]
NASAL_LABIAL = re.compile(r"n(?=[bp])")


def rules(w: str, name: bool = False) -> str:
    """Spell one lowercase Portuguese word by the regular rules alone, with no word list."""
    first_unstressed = _stress(w) > 0
    if len(w) > 2:
        for pt, mwl in ENDINGS:
            # A final -ia is stressed only when the word has no written accent: die, but stória. It applies after a
            # one-letter stem too (dia), the other endings after two letters or more (mais, pais stay).
            stem = 1 if pt in ("ia", "ias") else 2
            if w.endswith(pt) and len(w) >= len(pt) + stem and not (pt.startswith("ia") and ACCENT.search(w)):
                w = w[: -len(pt)] + mwl
                break
        else:
            if VERB_EU.search(w):
                w = w[:-2] + "iu"
    for pattern, repl in SPELLING:
        w = pattern.sub(repl, w)
    if first_unstressed:
        for pattern, repl in PRETONIC:
            w = pattern.sub(repl, w)
    for pattern, repl in SPELLING_LATE:
        w = pattern.sub(repl, w)
    # Mirandese writes the acute accent only: ciéncia, cuntemporáneo, trés. Corpus: â, ê, ô 105 times against
    # 2,242 in the Portuguese side.
    w = w.translate(ACUTE_ONLY)
    for pattern, repl in ENDING_SPELLING:
        w = pattern.sub(repl, w)
    # Mirandese has no v, Convenção p. 17, but proper names keep an official V (Virgílio); m before b and p,
    # Convenção p. 19: cumbite, cumpanheiro.
    return NASAL_LABIAL.sub("m", w if name else w.replace("v", "b"))


# A verb whose infinitive the word lists spell with another stem gives that stem to every form: ficar > quedar,
# ficaram > quedórun. data/verbs.tsv keeps the verbs whose forms the corpus writes that way (scripts/build_verbs.py).
LEXICON_VERB = _verb_table((r["pt"], r["mwl"]) for r in _rows("verbs.tsv"))


def word(w: str) -> str:
    """Translate one lowercase word with no context."""
    if w in NATIVE:
        return NATIVE[w]
    if w in CLOSED:
        return CLOSED[w]
    if verb := _conjugate(w, NATIVE_VERB):
        return verb
    if w in CONVENCAO:
        return CONVENCAO[w]
    if w in LEXICON:
        return _lh(LEXICON[w])
    if verb := _conjugate(w, LEXICON_VERB):
        return verb
    if "-" in w:
        head, *rest = w.split("-")
        head = rules(head) if rest[0] in INFINITIVE_CLITIC and head not in LEXICON else word(head)
        return "-".join([head] + [ENCLITIC.get(p, word(p)) for p in rest])
    return _lh(rules(w))


def _case(src: str, out: str) -> str:
    if src.isupper() and len(src) > 1:
        return out.upper()
    if src[:1].isupper():
        return out[:1].upper() + out[1:]
    return out


# A slot, a URL, an IP address, a file path, an e-mail address, a handle or tag, a word, a space or one other character.
# All but the word stay as they are. An address or a path ends on a character that is not punctuation, so the sentence
# punctuation after it stays outside. A POSIX path has two segments at least, so e/ou and 10/12/2024 are not paths.
_END = r"[^\s.,;:!?)\]}'\"»…]"
TOKEN = re.compile(r"\{[^}]*\}|https?://\S+"
                   rf"|(?<![\w.])\d{{1,3}}(?:\.\d{{1,3}}){{3}}(?::\d+)?(?:/\S*{_END})?"  # IP[:port][/path]
                   rf"|(?<![\w/.:-])/[\w.~+-]*[\w~+-](?:/[\w.~+-]*[\w~+-])+/?"  # POSIX absolute path
                   rf"|(?<!\w)[A-Za-z]:\\\S*{_END}"  # Windows path
                   r"|(?<!\w)[@#]\w{2,}(?:[.-]\w+)*|[\w.+-]+@[\w-]+(?:\.[\w-]+)+|[\w-]{2,}(?:\.[\w-]+)*\.[a-z]{2,}/\S*"
                   r"|www\.\S+|[^\W\d_]+(?:-[^\W\d_]+)*|\s+|.", re.UNICODE)
WORD = re.compile(r"[^\W\d_]+(?:-[^\W\d_]+)*", re.UNICODE)
ROMAN = re.compile(r"[IVXLCDM]+")


# Mirandese noun gender follows the ending as in Spanish and Asturian: -o is masculine, -a is feminine. Where the
# lexicon gives a noun whose ending has the other gender than the Portuguese noun (o solo > tierra, a criança > nino),
# the definite article follows the Mirandese noun: la tierra, l nino. Vasconcelos, Estudos de Philologia Mirandesa II,
# has the article with the noun in its texts: defender la tierra, Fai ú ciento, comiu l caldo todo.
ENDING_GENDER = {"o": "m", "a": "f"}
# Nouns whose ending does not show the gender, as a native speaker gives them: la fin, l'árble, la calor, l quelor, l delor.
NOUN_GENDER = {"fin": "f", "árble": "m", "arble": "m", "nariç": "f", "narizes": "f", "calor": "f", "quelor": "m", "delor": "m"}
# A noun that the speaker uses in the plural after an article: o nariz > las narizes.
PLURAL_AFTER_ARTICLE = {"nariç": "narizes"}
# A noun with no gender ending in Portuguese (ônibus) takes the gender of its Mirandese noun when a source gives it.
# carreira, the bus: La Fala Screbida (ALCM 2024), La spalda: "I toca, la carreira a çpejar garotos a bozear";
# Froles Mirandesas, Cuontas andrento outras cuontas: "la carreira apuis de çcarregar bagaiges i passageiros ne l Porto".
# Sendim grammar, preguntas.md l. 352, "ambas las carreiras", supports the gender.
SOURCED_GENDER = {"carreira": "f"}


def _gender(w: str, plural: bool):
    if plural:
        if not w.endswith("s"):
            return None
        w = w[:-1]
    return ENDING_GENDER.get(w[-1:])


# The forms of an article and of a contraction that ends in one, by gender and number: (m, f, m plural, f plural).
ARTICLE_FORMS = [("l", "la", "ls", "las"), ("pul", "pula", "puls", "pulas"), ("cul", "cula", "culs", "culas"),
                 ("ne l", "na", "ne ls", "nas"), ("al", "a la", "als", "a las")]
# The other determiners take the gender of a noun with a sourced gender only: the corpus keeps the Portuguese gender
# at the lexicon nouns of the other gender (un solo). Sendim grammar: artigo.md l. 289-291, pornomes.md l. 501-502.
OTHER_DETERMINERS = [("un", "ua", "uns", "uas"), ("dun", "dua", "duns", "duas"), ("nun", "nua", "nuns", "nuas"),
                     ("este", "esta", "estes", "estas"), ("esse", "essa", "esses", "essas")]
ARTICLE_FORM = {form: (forms, n) for forms in ARTICLE_FORMS + OTHER_DETERMINERS for n, form in enumerate(forms)}
OTHER_FORM = {form for forms in OTHER_DETERMINERS for form in forms}


def _retag(form: str, gender: str, plural: bool) -> str:
    """The article or contraction form with this gender and number."""
    head, _, last = form.rpartition(" ")
    if form not in ARTICLE_FORM and head and last in ARTICLE_FORM:
        return f"{head} {_retag(last, gender, plural)}"
    forms, _ = ARTICLE_FORM[form]
    return forms[(gender == "f") + 2 * plural]


def _article_form(form: str):
    """Whether the form is an article or ends in one, and whether that article is plural."""
    last = form if form in ARTICLE_FORM else form.rpartition(" ")[2]
    if last not in ARTICLE_FORM:
        return None
    return ARTICLE_FORM[last][1] >= 2


def _not_a_noun(tokens, i):
    """A name (o Ônibus Espacial is l Carreira Spacial in the corpus), a noun followed by espacial (l baibén), or a
    word that is no noun (o de uma)."""
    return (tokens[i][:1].isupper() or tokens[i].lower() in ("de", "em")
            or tokens[i + 2:i + 3] in (["espacial"], ["Espacial"], ["espaciais"], ["Espaciais"]))


def _article_gender(tokens, out, words):
    for n, i in enumerate(words[:-1]):
        # com o writes cul and blanks the article, so the noun is the next word that has output.
        nxt = next((w for w in words[n + 1:n + 3] if out[w]), None)
        form = out[i].lower()
        plural = _article_form(form)
        if plural is None or nxt is None or any(out[k].strip() for k in range(i + 1, nxt)):
            continue
        noun = out[nxt].lower()
        if form.rpartition(" ")[2] in OTHER_FORM and not (noun in SOURCED_GENDER or noun[:-1] in SOURCED_GENDER):
            continue
        if noun in PLURAL_AFTER_ARTICLE:
            out[nxt] = _case(out[nxt], PLURAL_AFTER_ARTICLE[noun])
            noun, plural = PLURAL_AFTER_ARTICLE[noun], True
        # A sourced noun after a plural determiner: ônibus is also the Portuguese plural, so the noun gets the -s.
        if (plural and noun in SOURCED_GENDER and not _not_a_noun(tokens, nxt)):
            out[nxt] = _case(out[nxt], noun + "s")
            noun = noun + "s"
        sourced = SOURCED_GENDER.get(noun[:-1] if plural else noun) == "f" and not _not_a_noun(tokens, nxt)
        stems = (noun, noun[:-1], noun[:-2]) if plural else (noun,)
        gender = next((NOUN_GENDER[w] for w in stems if w in NOUN_GENDER), None)
        if not gender:
            source = _gender(tokens[nxt].lower(), plural)
            # After a determiner a noun with no gender ending is masculine when it has the sourced feminine gender.
            if not source and sourced:
                source = "m"
            target = _gender(noun, plural)
            if not (source and target and source != target):
                continue
            gender = target
        out[i] = _case(out[i], _retag(form, gender, plural))


def translate(text: str) -> str:
    """Translate one sentence or line of European Portuguese."""
    text = unicodedata.normalize("NFC", text)
    if "\n" in text:
        return "\n".join(translate(line) for line in text.split("\n"))
    tokens = TOKEN.findall(text)
    words = [i for i, t in enumerate(tokens) if WORD.fullmatch(t)]
    out = list(tokens)
    skip = set()
    # The words alone decide whether the line is in capitals: a handle or an address in it keeps its own case.
    all_caps = "".join(tokens[w] for w in words).isupper()
    title_case = len(words) > 1 and all(tokens[w][:1].isupper() for w in words)
    for n, i in enumerate(words):
        if i in skip:
            continue
        low = tokens[i].lower()
        # A one-letter word between full stops and letters is an abbreviation (a.C., d.C.), and a Roman numeral is
        # a number.
        abbreviation = len(low) == 1 and tokens[i + 1:i + 2] == ["."] and WORD.match(tokens[i + 2] if i + 2 < len(tokens) else "")
        if abbreviation or ROMAN.fullmatch(tokens[i]):
            continue
        nxt = words[n + 1] if n + 1 < len(words) else None
        after = words[n + 2] if n + 2 < len(words) else None
        if (low == "com" and nxt == i + 2 and tokens[nxt].lower() in ("o", "a") and after == nxt + 2
                and tokens[after] in NAMES):
            out[i] = _case(tokens[i], "cun")
            out[i + 1] = out[nxt] = ""
            skip.add(nxt)
            continue
        # In title case (a heading) every word has a capital, so a common noun that is also a given name is
        # the noun: À Dor is al delor.
        name_case = not title_case or tokens[nxt if nxt is not None else i].lower() not in LEXICON
        if low in BEFORE_NAME and nxt == i + 2 and tokens[nxt] in NAMES and name_case:
            # a before a name that does not end in -a is the preposition: dedicados a Symmachus.
            if low == "a" and not tokens[nxt].endswith("a") and tokens[nxt] not in FEMININE:
                continue
            if low == "a" and _object_of_giving(tokens, i):
                continue
            motion = MOTION.fullmatch(next((t for t in reversed(tokens[:i]) if not t.isspace()), "").lower())
            # A name in the place list after a verb of motion is a place: chegou a Nova Iorque, foram a Lisboa.
            place = _place_name(tokens, nxt)
            if low == "a" and motion and place in PLACES and _place_ends(tokens, nxt, purpose=_city(place)):
                continue
            # Fomos a Lisboa e a Nova Iorque: a second place after the conjunction takes the same preposition.
            if low == "a" and place in PLACES and _after_place_a(tokens, i) and _place_ends(tokens, nxt, purpose=True, second=True):
                continue
            # Santa Tecla: after a verb of motion a name of a saint that ends the phrase is a place, in the list or not.
            # A word after it (vai a Santa Teresa falar) shows a subject. Nova Era is a place only in the list.
            if low == "a" and motion and tokens[nxt].lower() in SAINT and _place_ends(tokens, nxt):
                continue
            out[i] = _case(tokens[i], BEFORE_NAME[low])
            if not out[i]:
                out[i + 1] = ""
            continue
        # àquilo que is al que: the grammar, preguntas (dá toda la rezon al que dizes), and the corpus.
        if low == "àquilo" and nxt == i + 2 and tokens[nxt].lower() == "que":
            out[i] = _case(tokens[i], "al que")
            out[i + 1] = out[nxt] = ""
            skip.add(nxt)
            continue
        if low in ARTICLE_AFTER and nxt == i + 2 and tokens[nxt].lower() in ARTICLE_AFTER[low]:
            out[i] = _case(tokens[i], ARTICLE_AFTER[low][tokens[nxt].lower()])
            out[i + 1] = out[nxt] = ""
            skip.add(nxt)
            continue
        if low == "muito":
            out[i] = _case(tokens[i], _muito(tokens, words, n))
            continue
        # não before a pause is nó, and nun only before a verb: el dixo que nó.
        if low == "não" and nxt != i + 2:
            out[i] = _case(tokens[i], "nó")
            continue
        if low == "a" and _preposition(tokens, i, nxt):
            continue
        # nos before the verb is the object pronoun mos, Convenção p. 25: fai-mos. The corpus writes ne ls here.
        if low == "nos" and n and tokens[words[n - 1]].lower() in BEFORE_CLITIC and nxt is not None \
                and tokens[nxt].islower() and not tokens[nxt].endswith(("os", "as")):
            out[i] = _case(tokens[i], "mos")
            continue
        # An acronym in mixed-case text stays as it is: TV, IVA, EUA.
        if tokens[i].isupper() and len(low) > 1 and not all_caps:
            continue
        # The word after Santa or São is part of a name: Santa Tecla keeps Tecla, not boton. A list form that
        # spells the name differently (Agostinho, Agostico) stays.
        if (tokens[i][:1].isupper() and not tokens[i].isupper() and low in LEXICON and _follows_saint(tokens, i)
                and SequenceMatcher(None, low, LEXICON[low]).ratio() < NAME_SPELLING):
            continue
        # A capitalised word inside a sentence that is not a common word is a proper name, which keeps its V and
        # initial l-, Convenção p. 15 and 17. Place names with a Mirandese form are in the word list: Lisboua.
        if (tokens[i][:1].isupper() and not tokens[i].isupper() and not _starts_sentence(tokens, i)
                and low not in LEXICON and low not in CONVENCAO and low not in COMMON and "-" not in low):
            out[i] = _case(tokens[i], rules(low, name=True))
            continue
        out[i] = _case(tokens[i], word(low))
    # A one-letter capital reads as a word in a line of capitals: É is YE there, and Ye in a mixed-case line.
    if len(words) > 1 and all_caps:
        for i in words:
            if len(tokens[i]) == 1:
                out[i] = out[i].upper()
    _article_gender(tokens, out, words)
    return _elide("".join(out))


# muito is mui before an adjective or an adverb (mui grande, mui debrebe) and muito before a noun, a preposition or a
# pause, as a native speaker reports: Fai muitos dies. The nouns are those that follow muito in the gold files.
MUITO_BEFORE = {"de", "do", "da", "dos", "das", "a", "à", "ao", "aos", "às", "o", "os", "as", "um", "uma", "e", "ou",
                "em", "no", "na", "nos", "nas", "por", "pelo", "pela", "para", "com", "que", "se", "sobre", "mas",
                "porque", "quando", "como"}
MUITO_NOUN = {"tempo", "sucesso", "dinheiro", "cuidado", "trabalho", "interesse", "humor", "poder", "frio", "calor",
              "medo", "sono", "gosto", "jeito", "esforço", "respeito", "amor", "prazer", "barulho", "vento", "sol"}
# After these verbs muito is a quantity: há muito tempo, tenho muito trabalho.
MUITO_VERB = {"faz", "fazia", "fez", "há", "havia", "houve", "tem", "tenho", "tinha", "tive", "teve", "temos", "têm"}


def _muito(tokens, words, n):
    i, nxt = words[n], words[n + 1] if n + 1 < len(words) else None
    if nxt != i + 2:
        return "muito"
    w = tokens[nxt].lower()
    if w in MUITO_BEFORE or w in MUITO_NOUN or (n and tokens[words[n - 1]].lower() in MUITO_VERB):
        return "muito"
    return "mui"


SENTENCE_START = {".", "!", "?", "…", ":", "«", '"', "“", "—"}


# A list form below this similarity to the word is another word, not a spelling of the name.
NAME_SPELLING = 0.5
SAINT = {"santa", "santo", "santas", "santos", "são"}


def _follows_saint(tokens, i):
    return i >= 2 and tokens[i - 1] == " " and tokens[i - 2][:1].isupper() and tokens[i - 2].lower() in SAINT


def _starts_sentence(tokens, i):
    before = next((t for t in reversed(tokens[:i]) if not t.isspace()), None)
    return before is None or before in SENTENCE_START


# Verb forms that only mean motion. foi, foram and fui are left out: ser shares them (foi a Primeira Guerra Mundial).
MOTION = re.compile(r"vou|vais|vai|vamos|vão|ir|irei|irá|iremos|irão|cheg\w+|volt\w+|regress\w+|viaj\w+|desloc\w+")
# Forms that ir shares with ser: a city in the place list after them is a place. A country reads as a predicate
# (foi a Rússia, em 1889).
MOTION_OR_SER = re.compile(MOTION.pattern + r"|foi|foram|fui|fomos|foste")
# A word after the name that shows a subject, a complement or an infinitive, not a place that ends the phrase.
NAME_CONNECTOR = {"de", "do", "da", "dos", "das"}
NOT_AFTER_PLACE = {"a", "o", "as", "os", "de", "do", "da", "dos", "das", "que", "quem"}


def _place_name(tokens, i):
    """The name that starts at i: capitalised words and the connectors between them (Rio de Janeiro)."""
    words = []
    k = i
    while k < len(tokens):
        if tokens[k].isspace() and words and k + 1 < len(tokens):
            k += 1
            continue
        t = tokens[k]
        if not WORD.fullmatch(t):
            break
        if t[:1].isupper():
            words.append(t)
        elif t.lower() in NAME_CONNECTOR and words:
            words.append(t)
        else:
            break
        k += 1
    while words and words[-1] in NAME_CONNECTOR:
        words.pop()
    return " ".join(words)


TRANSPORT = {"comboio", "carro", "avião", "autocarro", "barco", "ônibus", "trem", "navio"}


def _plain_word(name):
    """True when a word of the name, bar the connectors, is a common word: Vitória, Esperança, Luz."""
    return any(w in COMMON for w in name.lower().split() if w not in NAME_CONNECTOR)


def _after_place_a(tokens, i):
    """True when the a at i follows e or ou and a place that a verb of motion governs: foram a Lisboa e a Porto.
    A purpose infinitive phrase may stand between the two places: foram a Lisboa ver o mar e a Porto. That
    extension is an inference, no source: the second a repeats the preposition of the first."""
    words = [k for k in range(i) if not tokens[k].isspace()]
    if len(words) < 3 or tokens[words[-1]].lower() not in {"e", "ou"}:
        return False
    for end in range(len(words) - 2, 0, -1):
        word = tokens[words[end]]
        if not WORD.fullmatch(word) or word.lower() in {"e", "ou", "que", "porque"}:
            return False
        if word[:1].isupper() and _motion_place_at(tokens, words, end):
            return True
        if INFINITIVE.search(word.lower()) and word.lower() not in NOUN_IN_R and tokens[words[end - 1]][:1].isupper() and WORD.fullmatch(tokens[words[end - 1]]) and _motion_place_at(tokens, words, end - 1):
            return True
    return False


def _motion_place_at(tokens, words, end):
    """True when the word at words[end] ends a place in the list that follows a, and a follows a verb of motion."""
    k = end
    while k > 0 and (tokens[words[k - 1]][:1].isupper() or tokens[words[k - 1]].lower() in NAME_CONNECTOR):
        k -= 1
    name = _place_name(tokens, words[k])
    before = tokens[words[k - 1]].lower() if k > 0 else ""
    return k >= 2 and before == "a" and name in PLACES and bool(MOTION_OR_SER.fullmatch(tokens[words[k - 2]].lower()))


# Endings that only a finite verb has (the preterite, imperfect, future and the third person plural of
# PT_AR, PT_ER and PT_IR); infinitives, participles and gerunds are not finite. The endings -a, -as, -e, -em and
# -ia are left out, because nouns and adverbs (ontem, história) end the same way.
FINITE_ENDING = re.compile(r"\w{2,}(ou|aram|eram|iram|iu|eu|ava|avam|ará|erá|irá|arão|erão|irão|am)")
FINITE_IRREGULAR = {"é", "são", "está", "estão", "foi", "foram", "fez", "fizeram", "disse", "disseram", "veio",
                    "vieram", "viu", "viram", "deu", "deram", "teve", "tiveram", "tem", "têm", "era", "eram",
                    "pôde", "puderam", "quis", "quiseram", "soube", "souberam", "pôs", "puseram", "trouxe",
                    "trouxeram"}


def _finite_verb(w):
    """True when the lowercase word w is a finite verb form, which a name before it is the subject of."""
    return w in FINITE_IRREGULAR or bool(FINITE_ENDING.fullmatch(w))


def _place_ends(tokens, i, purpose=False, second=False):
    """True when the name at i is a place: it ends the phrase or a lowercase word that is no subject follows.
    With purpose, an infinitive after the name is a purpose clause (foram a Lisboa ver o mar), not a subject.
    With second, a finite verb after the name shows a subject: Fomos a Lisboa e a Braga chegou."""
    rest = [t for t in tokens[i + 1:] if not t.isspace()]
    # skip the rest of the name: capitalised words and a connector between two of them (Rio de Janeiro)
    j = 0
    while j < len(rest) and WORD.fullmatch(rest[j]):
        if rest[j][:1].isupper():
            j += 1
        elif rest[j].lower() in NAME_CONNECTOR and j + 1 < len(rest) and rest[j + 1][:1].isupper():
            j += 2
        else:
            break
    nxt = rest[j] if j < len(rest) else ""
    if not WORD.fullmatch(nxt):
        return True
    w = nxt.lower()
    if w == "de" and rest[j + 1:j + 2] and rest[j + 1].lower() in TRANSPORT:
        return True
    if second and _finite_verb(w):
        return False
    return w not in NOT_AFTER_PLACE and (purpose or not (INFINITIVE.search(w) and w not in NOUN_IN_R))


def _city(name):
    """A city in the place list whose words are no common words: foi a Roma is motion, foi a Vitória is ser."""
    return PLACES.get(name) == "city" and not _plain_word(name)


def _preposition(tokens, i, nxt):
    after = tokens[i + 2] if i + 2 < len(tokens) else ""
    if after[:1].isdigit():
        return True
    if nxt != i + 2:
        return False
    name = tokens[nxt]
    # a before a name after a verb of motion is the preposition: Se fures a Miranda, Convenção p. 24 (a joins only
    # the masculine article), Vasconcellos vol. 2 p. 334. Elsewhere a capital also begins a common noun (a Astrologia).
    # The trigger also matches the nouns regresso, chegada and deslocação, which take the same preposition.
    before = next((t for t in reversed(tokens[:i]) if not t.isspace()), "").lower()
    if name[:1].isupper() and not name.isupper():
        if name.lower() not in COMMON and MOTION.fullmatch(before) and _place_ends(tokens, nxt):
            return True
        place = _place_name(tokens, nxt)
        if MOTION_OR_SER.fullmatch(before) and _city(place) and _place_ends(tokens, nxt, purpose=True):
            return True
    # Fomos a Lisboa e a Porto: a second place after the conjunction takes the same preposition.
    if name[:1].isupper() and _place_name(tokens, nxt) in PLACES and _after_place_a(tokens, i) and _place_ends(tokens, nxt, purpose=True, second=True):
        return True
    w = name.lower()
    return w in PREP_A_BEFORE or (bool(INFINITIVE.search(w)) and w not in NOUN_IN_R)


# la before a vowel > l', Convenção p. 21: l'alma. The corpus elides the masculine l, de > d' and que > qu' the
# same way, and all four before h: l'home, d'hoije. Counts in the train split: d' 629 against de 64, qu' 415
# against que 14. The corpus keeps the word whole before a capital (l Eigito, de Abril: 599 against 6) and mostly
# before an accented vowel: la época, la única. An enclitic after a hyphen does not elide: cumprá-la i.
ELIDE = re.compile(r"(?<![\w-])([Ll]a|[Ll]|[Dd]e|[Qq]ue) (?=h?[aeiou])")


def _elide(text: str) -> str:
    return ELIDE.sub(lambda m: m.group(1)[:-1] + "'" if m.group(1).lower() == "que" else m.group(1)[0] + "'", text)


def main():
    for line in sys.stdin:
        print(translate(line.rstrip("\n")))


if __name__ == "__main__":
    main()
