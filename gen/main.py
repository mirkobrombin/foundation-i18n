"""Writes src/data*.fn from the CLDR.

Usage: main.py DIRECTORY, which holds the packages cldr-core, cldr-numbers-full, cldr-dates-full and cldr-misc-full of
npm, unpacked as core, numbers-full, dates-full and misc-full.

Each language is a text. A line `[name parent` starts a locale, and each line after it is a key, a blank and a value. A
locale has only what differs from its parent. Marks that nobody can see are written as `^` and a letter.
"""

import json
import re
import sys
import unicodedata

ROOT = sys.argv[1]
MARKS = {"\u00a0": "^s", "\u202f": "^n", "\u200f": "^r", "\u200e": "^l", "\u061c": "^c", "\u2009": "^t", "\u200b": "^z",
         "\u200c": "^j", "\u200d": "^w"}
UNITS = ["second", "minute", "hour", "day", "week", "month", "quarter", "year"]


def load(path):
    with open("%s/%s" % (ROOT, path), encoding="utf-8") as file:
        return json.load(file)


def core(name):
    return load("core/package/supplemental/%s.json" % name)["supplemental"]


def main(package, name, part):
    return load("%s/package/main/%s/%s.json" % (package, name, part))["main"][name]


SYSTEMS = core("numberingSystems")["numberingSystems"]


def row(values):
    values = [value if isinstance(value, str) else value["_value"] for value in values]
    assert not any("|" in value for value in values), values
    return "|".join(values)


def counted(patterns):
    return row(["%s=%s" % (key.split("-count-")[1], value) for key, value in patterns.items() if "-count-" in key])


def numbers(name, out):
    data = main("numbers-full", name, "numbers")["numbers"]
    system = data["defaultNumberingSystem"]
    end = "-numberSystem-" + system
    signs = data["symbols" + end]
    if system != "latn":
        out["digits"] = SYSTEMS[system]["_digits"]
    out["signs"] = row([signs[key] for key in ("decimal", "group", "minusSign", "plusSign", "percentSign")])
    out["least"] = data["minimumGroupingDigits"]
    if "currencyDecimal" in signs or "currencyGroup" in signs:
        out["money-signs"] = row([signs.get("currencyDecimal", signs["decimal"]), signs.get("currencyGroup", signs["group"])])
    else:
        out["money-signs"] = row([signs["decimal"], signs["group"]])
    out["number"] = data["decimalFormats" + end]["standard"]
    out["percent"] = data["percentFormats" + end]["standard"]
    money = data["currencyFormats" + end]
    out["money"] = money["standard"]
    out["code"] = money.get("standard-alphaNextToNumber", money["standard"])
    for code, one in main("numbers-full", name, "currencies")["numbers"]["currencies"].items():
        out["$" + code] = one.get("symbol", code)


def dates(name, out):
    data = main("dates-full", name, "ca-gregorian")["dates"]["calendars"]["gregorian"]
    for short, use in (("", "format"), ("own-", "stand-alone")):
        for width, key in (("wide", "wide"), ("abbreviated", "short")):
            out["%smonths-%s" % (short, key)] = row(data["months"][use][width].values())
            out["%sdays-%s" % (short, key)] = row(data["days"][use][width].values())
    out["halves"] = row([data["dayPeriods"]["format"]["abbreviated"][key] for key in ("am", "pm")])
    out["era"] = data["eras"]["eraAbbr"]["1"]
    sizes = ("full", "long", "medium", "short")
    out["dates"] = row([data["dateFormats"][size] for size in sizes])
    out["times"] = row([data["timeFormats"][size] for size in ("medium", "short")])
    if any("B" in re.sub("'[^']*'", "", data["timeFormats"][size]) for size in ("medium", "short")):
        rules = core("dayPeriods")["dayPeriodRuleSet"][name if name in core("dayPeriods")["dayPeriodRuleSet"] else name.split("-")[0]]
        out["periods"] = row(["%s-%s=%s" % (one["_from"], one["_before"], data["dayPeriods"]["format"]["abbreviated"][key])
                              for key, one in rules.items() if "_from" in one])
    joined = data["dateTimeFormats-atTime"]["standard"]
    out["both"] = row([joined[size] for size in sizes])
    fields = main("dates-full", name, "dateFields")["dates"]["fields"]
    for unit in UNITS:
        field = fields[unit]
        out["near-" + unit] = row(["%s=%s" % (key[14:], value) for key, value in field.items() if key.startswith("relative-type-")])
        out["next-" + unit] = counted(field["relativeTime-type-future"])
        out["past-" + unit] = counted(field["relativeTime-type-past"])


def lists(name, out):
    data = main("misc-full", name, "listPatterns")["listPatterns"]
    for key, kind in (("and", "standard"), ("or", "or")):
        one = data["listPattern-type-" + kind]
        out[key] = row([one[part] for part in ("2", "start", "middle", "end")])


def fields(name):
    out = {}
    numbers(name, out)
    dates(name, out)
    lists(name, out)
    return out


def width(text):
    return sum(2 if unicodedata.east_asian_width(sign) in "WF" else 1 for sign in text)


def literal(text):
    return '"%s"' % text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def pieces(text):
    """Cuts a line into literals that fit into the width of the source."""
    for mark, sign in MARKS.items():
        text = text.replace(mark, sign)
    assert text.isprintable(), ascii(text)
    out, now = [], ""
    for sign in text + "\n":
        # Marks stay with the letter that they belong to.
        if width(literal(now + sign)) > 68 and not unicodedata.combining(sign) and unicodedata.category(sign) != "Mc":
            out.append(literal(now))
            now = ""
        now += sign
    return out + [literal(now)]


PARENTS = core("parentLocales")["parentLocales"]["parentLocale"]
LEVELS = load("core/package/coverageLevels.json")["effectiveCoverageLevels"]
PRESENT = set(load("core/package/availableLocales.json")["availableLocales"]["full"])
NAMES = sorted(name for name in PRESENT if LEVELS.get(name) in ("modern", "moderate") and not name.startswith("hi-Latn"))


def parent(name):
    if name in PARENTS:
        up = PARENTS[name]
    else:
        up = name.rpartition("-")[0]
    if up and up not in PRESENT:
        return parent(up)
    if up in ("", "root", "und") or up.split("-")[0] != name.split("-")[0]:
        return ""
    return up


def language(names):
    lines = []
    for name in names:
        up = parent(name)
        assert not up or up in names, (name, up)
        old = fields(up) if up else {}
        lines.append("[%s %s" % (name, up))
        for key, value in fields(name).items():
            plain = key[1:] if key[0] == "$" else None
            if old.get(key, plain) != value:
                lines.append("%s %s" % (key, value))
        if up and "digits" in old and "digits" not in fields(name):
            lines.append("digits 0123456789")
    return lines


def function(name, lines, note):
    parts = []
    for line in lines:
        parts += pieces(line)
    body = " +\n        ".join(parts)
    return "// %s\nfn %s() String {\n    %s\n}\n" % (note, name, body)


def rules(kind):
    data = core(kind)["plurals-type-" + ("cardinal" if kind == "plurals" else "ordinal")]
    groups = {}
    for name, one in data.items():
        text = row(["%s:%s" % (key[17:], re.sub(r"\s*@.*", "", rule)) for key, rule in one.items() if key != "pluralRule-count-other"])
        groups.setdefault(text, []).append(name)
    return ["%s;%s" % (" ".join(sorted(names)), text) for text, names in sorted(groups.items()) if text]


def aliases():
    out = []
    likely = core("likelySubtags")["likelySubtags"]
    written = {name for name in NAMES if re.fullmatch("[a-z]+-[A-Z][a-z]{3}", name)}
    for name, full in sorted(likely.items()):
        base = "-".join(full.split("-")[:2])
        if re.fullmatch("[a-z]+-[A-Z]{2}", name) and name not in NAMES and base in written:
            out.append("%s %s" % (name, full if full in NAMES else base))
    for name, one in sorted(core("aliases")["metadata"]["alias"]["languageAlias"].items()):
        new = one["_replacement"]
        if re.fullmatch("[a-z]{2,3}", name) and new in NAMES and name not in NAMES and one["_reason"] != "overlong":
            out.append("%s %s" % (name, new))
    return out


def digits():
    out = {}
    for code, one in core("currencyData")["currencyData"]["fractions"].items():
        if code != "DEFAULT" and one["_digits"] != "2":
            out.setdefault(one["_digits"], []).append(code)
    return ["%s %s" % (count, " ".join(codes)) for count, codes in sorted(out.items())]




def write():
    groups = {}
    for name in NAMES:
        groups.setdefault(name.split("-")[0], []).append(name)
    names = sorted(groups)
    texts = [language(groups[name]) for name in names]
    file, size, count = [], 0, 0
    for at, lines in enumerate(texts):
        file.append(function("language%d" % at, lines, "Holds " + names[at] + "."))
        size += sum(len(line) for line in lines)
        if size > 60000 or at == len(texts) - 1:
            with open("src/data%02d.fn" % count, "w", encoding="utf-8") as out:
                out.write("package i18n\n\n" + "\n".join(file))
            file, size, count = [], 0, count + 1
    with open("src/data.fn", "w", encoding="utf-8") as out:
        out.write("package i18n\n\n")
        out.write(function("languageNames", names, "Lists the languages that are known.") + "\n")
        out.write(function("cardinals", rules("plurals"), "Holds languages and their rules for counts.") + "\n")
        out.write(function("ordinals", rules("ordinals"), "Holds languages and their rules for places in a row.") + "\n")
        out.write(function("aliases", aliases(), "Holds other names of locales.") + "\n")
        out.write(function("moneyDigits", digits(), "Holds counts of digits after the point, and the currencies.") + "\n")
        out.write("// Returns the text of a language.\nfn languageText(at usize) String {\n    const ten Option<usize> = .Some(at / 10)\n    match ten {\n")
        for ten in range(0, len(names), 10):
            out.write("        Some(%d): languages%d(.Some(at %% 10))\n" % (ten // 10, ten // 10))
        out.write('        _: ""\n    }\n}\n')
        for ten in range(0, len(names), 10):
            out.write("\nfn languages%d(at Option<usize>) String {\n    match at {\n" % (ten // 10))
            for at in range(ten, min(ten + 10, len(names))):
                out.write("        Some(%d): language%d()\n" % (at % 10, at))
            out.write('        _: ""\n    }\n}\n')
    print(len(names), "languages,", len(NAMES), "locales")


write()
