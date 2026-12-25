# i18n

Numbers, money, dates, lists and messages the way each language writes them, for Foundation programs.

The package holds the data of the [CLDR](https://cldr.unicode.org) 48.2 for 115 languages and their countries, 443
locales in all. It needs no files and no other library.

- `Find` gives the customs of a locale such as `it`, `de-AT` or `zh_Hant_HK`. `Choose` picks among your languages the
  one that fits a header `Accept-Language` best.
- `Number`, `Fixed`, `Integer`, `Percent` and `Money` write numbers, `Currency` the sign of a currency.
- `Date`, `Time` and `DateTime` write moments in four sizes. `Month` and `Weekday` give names.
- `Relative` writes `3 days ago`, and `Near` prefers words such as `yesterday`.
- `And` and `Or` join words.
- `Plural` and `Ordinal` tell which form of a word a number needs.
- `NewCatalog` holds the messages of a program in the format of ICU. `ParseMessage` reads a single one.

## Messages

```
{who} has {count, plural, =0 {no files} one {# file} other {# files}}.
{gender, select, female {her} male {his} other {their}} {place, selectordinal, one {#st} two {#nd} few {#rd} other {#th}} try
{price, number} {share, number, percent} {when, date, long} {when, time, short}
```

`#` is the number of the choice around it. `'{'` writes a bracket, and `''` a single quote. `plural` also knows
`offset:1`. The skeletons of ICU, `::`, are not supported.

## Limits

The calendar is the Gregorian one everywhere, and times do not name their zone. Short numbers such as `1.2K`, units and
the names of countries and currencies are not here.

## Use

```
dependency decimal ^0.1.0 registry foundation
dependency i18n ^0.1.0 registry foundation
```

```foundation
import decimal
import i18n

fn bill(language String, total decimal.Decimal) Option<String> {
    const locale = i18n.Find(language) else {
        return .None
    }
    .Some(locale.Money(total, "EUR"))
}
```

`bill("it", …)` gives `1.234,50 €` and `bill("en", …)` gives `€1,234.50`.

The tests compare 20152 numbers, dates, lists and messages in all these locales with what ICU writes through Node.
`gen/main.py` makes the data and `gen/cases.mjs` the cases.

## License

MIT OR Apache-2.0. The data in `src/data*.fn` is under the [Unicode License](https://www.unicode.org/license.txt).
