// Writes testdata/cases.txt: what the Intl of Node makes of numbers, dates,
// lists and messages. Node must have the CLDR version of src/data*.fn, and the
// package intl-messageformat must be in node_modules of the current directory.
//
// Usage: node cases.mjs PATH-OF-THE-PACKAGE
import { readFileSync, writeFileSync } from "node:fs"
import { createRequire } from "node:module"

const { IntlMessageFormat } = createRequire(process.cwd() + "/")("intl-messageformat")
const root = process.argv[2]
const names = []
for (let at = 0; ; at++) {
  let text
  try {
    text = readFileSync(`${root}/src/data${String(at).padStart(2, "0")}.fn`, "utf8")
  } catch {
    break
  }
  for (const found of text.matchAll(/"\[([A-Za-z0-9-]+) /g)) names.push(found[1])
}
let state = 7
const random = (count) => {
  state = (state * 48271) % 2147483647
  return state % count
}
const pick = (list) => list[random(list.length)]
const out = []
const unknown = []
const add = (...fields) => {
  if (fields.some((field) => /[\t\n]/.test(field))) throw fields
  out.push(fields.join("\t"))
}
const number = () => {
  const whole = pick(["0", "1", "2", "3", "5", "11", "21", "100", "999", "1000", "1234", "12345", "1000000", "123456789"])
  return pick(["", "", "-"]) + whole + pick(["", "", ".5", ".05", ".125", ".9996", ".25"])
}
const money = ["USD", "EUR", "JPY", "GBP", "CHF", "INR", "KWD", "CAD", "BRL", "XXX"]
const lists = [
  ["A", "B", "C", "D"],
  ["Hugo", "iglesia", "ocho", "hielo"],
  ["11", "hijo", "8", "Ola"],
  ["אב", "גד", "הו", "זח"],
]
const units = ["second", "minute", "hour", "day", "week", "month", "quarter", "year"]
const sizes = ["full", "long", "medium", "short"]
const plain = { roundingMode: "halfExpand" }
const messages = [
  ["it", "{n, plural, =0 {nessuno} one {# file} other {# file di {who}}}"],
  ["en", "{n, plural, offset:1 =0 {nobody} =1 {{who}} one {{who} and # other} other {{who} and # others}}"],
  ["pl", "{n, plural, one {# plik} few {# pliki} many {# plików} other {# pliku}}"],
  ["ar", "{n, plural, zero {z #} one {o #} two {t #} few {f #} many {m #} other {x #}}"],
  ["en", "{n, selectordinal, one {#st} two {#nd} few {#rd} other {#th}} '{'{who}'}' it''s o'clock"],
  ["en", "{who, select, Bo {he {n, plural, one {has # cat} other {has # cats}}} other {they}} #"],
  ["de", "{n, number} {n, number, percent} {n, number, integer} {d, date, short} {d, time, short} {d, date, full}"],
  ["en", "'{who}' {who} '#' {n, plural, other {'#' # '{'}}"],
]

for (const name of names) {
  const latin = new Intl.Locale(name, { calendar: "gregory" })
  const isKnown = (kind) => new Intl[kind](name).resolvedOptions().locale === name
  if (!isKnown("NumberFormat")) {
    unknown.push(name)
    continue
  }
  // ICU does not find the signs that some countries of the CLDR have for money
  // in English, though it has them for numbers. In Cape Verde it takes the sign
  // of the own currency for all others.
  const marks = (options) => new Intl.NumberFormat(name, options).formatToParts(1234567.5).filter((one) => one.type === "group" || one.type === "decimal").map((one) => one.value).join("")
  const isEnglish = /^en-[A-Z]{2}$/.test(name) && marks({}) !== marks({ style: "currency", currency: "EUR" })
  const hasMoney = !isEnglish && name !== "pt-CV"
  for (let at = 0; at < 4; at++) {
    const value = number()
    const most = random(4)
    const code = pick(money)
    // A zero keeps no sign here.
    const make = (options) => new Intl.NumberFormat(name, { ...plain, ...options, signDisplay: "negative" }).format(value)
    add("number", name, value, most, make({ maximumFractionDigits: most }))
    add("fixed", name, value, most, make({ minimumFractionDigits: most, maximumFractionDigits: most }))
    add("percent", name, value, most, make({ style: "percent", maximumFractionDigits: most }))
    if (hasMoney) add("money", name, value, code, make({ style: "currency", currency: code }))
    if (isKnown("PluralRules")) add("plural", name, value, "", new Intl.PluralRules(name, { maximumFractionDigits: 9 }).select(value))
    const place = pick([1, 2, 3, 4, 7, 8, 11, 12, 13, 21, 22, 23, 80, 101, 1000])
    if (isKnown("PluralRules")) add("ordinal", name, place, "", new Intl.PluralRules(name, { type: "ordinal" }).select(place))
    const stamp = random(2000000000) * 2 - 500000000
    const day = pick(sizes)
    const time = pick(["medium", "short"])
    const date = (options) => new Intl.DateTimeFormat(latin, { ...options, timeZone: "UTC" }).format(stamp * 1000)
    add("date", name, stamp, day, date({ dateStyle: day }))
    add("time", name, stamp, time, date({ timeStyle: time }))
    // The data has a comma here that ICU has not.
    if (name !== "fr-ML") add("both", name, stamp, `${day} ${time}`, date({ dateStyle: day, timeStyle: time }))
    const count = pick([-2, -1, 0, 1, 2, 5, -21, 1000])
    const unit = pick(units)
    add("relative", name, count, unit, new Intl.RelativeTimeFormat(name).format(count, unit))
    add("near", name, count, unit, new Intl.RelativeTimeFormat(name, { numeric: "auto" }).format(count, unit))
    const words = pick(lists).slice(0, at + 1)
    add("and", name, words.join(" "), "", new Intl.ListFormat(name).format(words))
    add("or", name, words.join(" "), "", new Intl.ListFormat(name, { type: "disjunction" }).format(words))
  }
}
const formats = { date: {}, time: {} }
const none = {}
for (const key of ["year", "month", "day", "weekday", "hour", "minute", "second", "timeZoneName"]) none[key] = undefined
for (const size of sizes) {
  formats.date[size] = { ...none, dateStyle: size, timeZone: "UTC" }
  formats.time[size] = { ...none, timeStyle: size, timeZone: "UTC" }
}
for (const [name, source] of messages) {
  for (const n of [0, 1, 2, 3, 5, 11, 22, 23, 100, 1234]) {
    for (const who of ["Bo", "Åsa"]) {
      const values = { n, who, d: 1700000000000 }
      add("message", name, `${n} ${who}`, source, new IntlMessageFormat(source, name, formats).format(values))
    }
  }
}
writeFileSync(`${root}/testdata/cases.txt`, out.join("\n") + "\n")
console.log("not known by Node:", unknown.join(" "))
console.log(names.length, "locales,", out.length, "cases")
