from datetime import datetime, timezone
import unittest

from fusitask.model.date_forms import resolve_date, resolve_period


# A Monday, with a time that differs from the 09:00 default.
REFERENCE = datetime(2026, 11, 23, 14, 20, 5, tzinfo=timezone.utc)


class DateFormTests(unittest.TestCase):
    def test_date_time_fields_resolve_every_form(self):
        for text, expected in (
            ("today", "2026-11-23T09:00:00Z"),
            ("tomorrow", "2026-11-24T09:00:00Z"),
            ("yesterday", "2026-11-22T09:00:00Z"),
            ("now", "2026-11-23T14:20:05Z"),
            ("in a week", "2026-11-30T09:00:00Z"),
            ("in week", "2026-11-30T09:00:00Z"),
            ("in 1w", "2026-11-30T09:00:00Z"),
            ("  IN  1   Week ", "2026-11-30T09:00:00Z"),
            ("in 0 days", "2026-11-23T09:00:00Z"),
            ("in 2 days", "2026-11-25T09:00:00Z"),
            ("in 1 week and 2 days", "2026-12-02T09:00:00Z"),
            ("in 1wk, 2d", "2026-12-02T09:00:00Z"),
            ("in 3 months", "2027-02-23T09:00:00Z"),
            ("in 1 mo", "2026-12-23T09:00:00Z"),
            ("in 2 yrs", "2028-11-23T09:00:00Z"),
            ("in an hour", "2026-11-23T15:20:05Z"),
            ("in 90 mins", "2026-11-23T15:50:05Z"),
            ("in 2d 3h", "2026-11-25T17:20:05Z"),
            ("2 days ago", "2026-11-21T09:00:00Z"),
            ("a month ago", "2026-10-23T09:00:00Z"),
            ("3h ago", "2026-11-23T11:20:05Z"),
            ("monday", "2026-11-23T09:00:00Z"),
            ("next monday", "2026-11-30T09:00:00Z"),
            ("fri", "2026-11-27T09:00:00Z"),
            ("Next Sun", "2026-11-29T09:00:00Z"),
            ("5", "2026-11-05T09:00:00Z"),
            ("05.12", "2026-12-05T09:00:00Z"),
            ("5.12.2027", "2027-12-05T09:00:00Z"),
            ("2026-12-05", "2026-12-05T09:00:00Z"),
            ("tomorrow 14:30", "2026-11-24T14:30:00Z"),
            ("in 2 days 8:05", "2026-11-25T08:05:00Z"),
            ("fri 00:00", "2026-11-27T00:00:00Z"),
            ("2026-11-23T09:00:00Z", "2026-11-23T09:00:00Z"),
            (" 2026-11-23T09:00:00.5Z ", "2026-11-23T09:00:00.5Z"),
        ):
            with self.subTest(text=text):
                self.assertEqual(resolve_date(text, REFERENCE, with_time=True), expected)

    def test_months_and_years_end_on_the_last_day_of_a_shorter_month(self):
        for reference, text, expected in (
            (datetime(2027, 1, 31, tzinfo=timezone.utc), "in 1 month", "2027-02-28"),
            # Months apply before days.
            (datetime(2027, 1, 31, tzinfo=timezone.utc), "in 1 month 1 day", "2027-03-01"),
            (datetime(2028, 2, 29, tzinfo=timezone.utc), "in 1 year", "2029-02-28"),
            (datetime(2027, 3, 31, tzinfo=timezone.utc), "1 month ago", "2027-02-28"),
        ):
            with self.subTest(text=text, reference=reference):
                self.assertEqual(resolve_date(text, reference, with_time=False), expected)

    def test_date_fields_write_dates(self):
        for text, expected in (("tomorrow", "2026-11-24"), ("05.12", "2026-12-05"), ("2026-12-05", "2026-12-05")):
            with self.subTest(text=text):
                self.assertEqual(resolve_date(text, REFERENCE, with_time=False), expected)

    def test_refusals_name_the_expected_form(self):
        for text, with_time, error in (
            ("someday", True, "a date such as today"),
            ("next week", True, "a date such as today"),
            ("in 2 m", True, "min for minutes or mo for months"),
            ("in 1 week 1 week", True, "the unit week only once"),
            ("in 3 dayz", True, "a unit such as days, weeks or months instead of 'dayz'"),
            ("in 2", True, "a unit after 2"),
            ("31.02", True, "an existing date instead of 31.02"),
            ("2026-02-30", True, "an existing date"),
            ("tomorrow 24:00", True, "a time from 00:00 to 23:59"),
            ("in 9000 years", True, "a date in the years 1-9999"),
            ("in 999999999 days", True, "a date in the years 1-9999"),
            ("in 3 hours 14:30", True, "a time only after a date"),
            ("now 14:30", True, "a time only after a date"),
            ("2 weeks", True, "in 2 weeks for a date from today, or 2 weeks in FIELD_DURATION"),
            ("in 3 hours", False, "a date without now, hours or minutes"),
            ("now", False, "a date without now, hours or minutes"),
            ("tomorrow 14:30", False, "a date without a time"),
        ):
            with self.subTest(text=text, with_time=with_time):
                with self.assertRaisesRegex(ValueError, error):
                    resolve_date(text, REFERENCE, with_time=with_time)


class PeriodFormTests(unittest.TestCase):
    def test_periods_resolve_to_canonical_durations(self):
        for text, start, expected in (
            ("2 weeks", None, "P14D"),
            ("a week", None, "P7D"),
            ("Week", None, "P7D"),
            ("36h", None, "P1DT12H"),
            ("1w 3d", None, "P10D"),
            ("1 week, 3 days", None, "P10D"),
            ("1 week and 3 days", None, "P10D"),
            ("90 min", None, "PT1H30M"),
            ("0 days", None, "PT0S"),
            ("P14D", None, "P14D"),
            (" PT36H ", None, "PT36H"),
            ("1 month", "2026-11-23T09:00:00Z", "P30D"),
            ("1 month", "2027-01-31T09:00:00Z", "P28D"),
            ("1 month 2 days", "2026-11-23T09:00:00Z", "P32D"),
            ("1 year", "2026-11-23T09:00:00Z", "P365D"),
        ):
            with self.subTest(text=text, start=start):
                self.assertEqual(resolve_period(text, start), expected)

    def test_period_refusals_name_the_expected_form(self):
        for text, start, error in (
            ("2", None, "a unit after 2"),
            ("2 m", None, "min for minutes or mo for months"),
            ("and", None, "a period such as 2 weeks"),
            ("two weeks", None, "a unit such as days, weeks or months instead of 'two'"),
            ("1 month", None, "a FIELD_START_TIME to count months or years from"),
        ):
            with self.subTest(text=text):
                with self.assertRaisesRegex(ValueError, error):
                    resolve_period(text, start)


if __name__ == "__main__":
    unittest.main()
