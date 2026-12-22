# ![icon](https://raw.githack.com/FortAwesome/Font-Awesome/master/svgs/solid/calendar-day.svg) Today In History

An [OpenVoiceOS](https://www.openvoiceos.org) skill that reports historical events for today or for any other calendar day. The data comes from [Wikipedia](https://www.wikipedia.org).

## About

The skill does not query Wikipedia or the muffinlabs API at runtime. Dialog files in the native OVOS format were generated for English and added to the translation platform. This lets the skill work offline and in multiple languages.

## Examples

* "What happened today in history?"
* "Who was born today in history?"
* "Who died today in history?"
* "Tell me about events in history on December 12th"
* "What historical events happened on June 16th?"
* "What happened in the year 1492?"
* "Tell me more"
* "What's another event?"

Each answer to a date or year request starts with the day and month of the event, for example "june sixteenth, nineteen forty eight - ...".

## Related projects

* [OpenVoiceOS/ovos-date-parser](https://github.com/OpenVoiceOS/ovos-date-parser) parses the calendar date from the request.

## License

The historical data was gathered from [muffinista/really-simple-history-api](https://github.com/muffinista/really-simple-history-api). It is also available from [history.muffinlabs.com](https://history.muffinlabs.com/).

The historical data is licensed under CC BY-SA 3.0, the license Wikipedia uses for its data.

## Category

**Information**

## Tags

#History
#Trivia
