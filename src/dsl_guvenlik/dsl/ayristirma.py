import json
from importlib.resources import files

from lark import Lark, Transformer, UnexpectedInput, v_args
from lark.exceptions import VisitError

from dsl_guvenlik.dsl.kural import AlanKosulu, KuralTaslagi, OlaySecimi, Tespit


_AYRISTIRICI = Lark(
    files(__package__).joinpath("kurallar.lark").read_text(encoding="utf-8"),
    parser="lalr",
)


@v_args(inline=True)
class _TaslakDonusturucu(Transformer):
    def start(self, name, sources, tespit, seconds, group, *son):
        excluded_ips, message = ((), son[0]) if len(son) == 1 else son
        return KuralTaslagi(str(name), sources, tespit, seconds, group, message, excluded_ips)

    def sources(self, *names):
        return tuple(str(name) for name in names)

    def event_ref(self, source, event_type):
        return OlaySecimi(str(source), str(event_type))

    def count(self, event, threshold):
        return Tespit("sayim", (event,), int(threshold))

    def unique(self, event, field, threshold):
        return Tespit("benzersiz", (event,), int(threshold), str(field))

    def condition(self, event, *kosullar):
        return Tespit("alan", (event,), kosullar=tuple(kosullar))

    def sequence(self, first, second, threshold):
        return Tespit("sirali", (first, second), int(threshold))

    def together(self, first, second):
        return Tespit("birlikte", (first, second))

    def predicate(self, field, operator, value):
        return AlanKosulu(str(field), str(operator), value)

    def string(self, value):
        return json.loads(value)

    def integer(self, value):
        return int(value)

    def window(self, seconds):
        return int(seconds)

    def group(self, field):
        return str(field)

    def exclusions(self, *ips):
        return tuple(json.loads(ip) for ip in ips)

    def alert(self, message):
        return json.loads(message)


def ayristir(metin: str) -> KuralTaslagi:
    try:
        agac = _AYRISTIRICI.parse(metin)
        return _TaslakDonusturucu().transform(agac)
    except UnexpectedInput as hata:
        konum = f"satır {hata.line}, sütun {hata.column}"
        raise ValueError(f"DSL sözdizimi hatası ({konum}).") from hata
    except VisitError as hata:
        if isinstance(hata.orig_exc, ValueError):
            raise ValueError(f"DSL kural değeri geçersiz: {hata.orig_exc}") from hata
        raise
