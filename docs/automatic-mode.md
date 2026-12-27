# Hymn selection

## Automatic

Select a Liturgical Calendar sensor in **Configure → Settings**. Automatic
routines and the **Automatic hymn** media item use the calendar’s celebration
and season to score the hymn catalog. Feast, saint, category and season
matches influence the choice. Where suitable alternatives exist, the
integration avoids recently selected hymns during the running session.

The optional Liturgy of the Hours preference favors themes associated with
Matins, Lauds, daytime prayer, Vespers or Compline. It does not schedule
playback. Set the routine’s times separately.

If the calendar day is unavailable, automatic selection cannot proceed.
Check the Home Assistant logs and the selected sensor.

## Category

A Category routine chooses from the selected hymn categories. Use it when
you want a devotional theme, such as Marian or Eucharistic, without choosing
a particular hymn. Category selection does not require a calendar unless
you also request calendar-dependent conditions through the selection action.

For direct calls and available filters, see [Actions](actions.md).
