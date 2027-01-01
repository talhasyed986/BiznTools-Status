import datetime
import unittest

from check import Homepage, ORIGIN, PAYCHECK, PaycheckPage, observation_interval_seconds


class HomepageTests(unittest.TestCase):
    canonical = f'<link href="{ORIGIN}" rel="canonical">'
    heading = '<h1>Find <span>a useful tool</span></h1>'
    directory = '<a href="/tools">Browse tools</a>'

    def test_accepts_editorial_copy_changes(self):
        self.assertTrue(Homepage().matches(self.canonical + self.heading + self.directory))
        self.assertTrue(Homepage().matches(
            f'<link rel="canonical" href="{ORIGIN}/"><h1>New headline</h1>'
            f'<a href="{ORIGIN}/tools">Choose a calculator</a>'
        ))

    def test_rejects_wrong_page_or_missing_visible_navigation(self):
        wrong = f'<link rel="canonical" href="{ORIGIN}/tools">'
        for body in (
            wrong + self.heading + self.directory,
            self.canonical + wrong + self.heading + self.directory,
            self.canonical + '<h1> </h1>' + self.directory,
            self.canonical + self.heading,
            f'<script type="text/plain">{self.canonical}{self.heading}{self.directory}</script>',
        ):
            with self.subTest(body=body):
                self.assertFalse(Homepage().matches(body))

class ObservationIntervalTests(unittest.TestCase):
    now = datetime.datetime(2026, 11, 26, 14, 5, tzinfo=datetime.timezone.utc)

    def test_elapsed_seconds_from_previous_observation(self):
        previous = {'at_utc': '2026-11-26T05:05:00+00:00'}
        self.assertEqual(observation_interval_seconds(previous, self.now), 32400)

    def test_unavailable_or_future_timestamp_is_unknown(self):
        for previous in [None, {}, {'at_utc': 'bad'}, {'at_utc': '2026-12-01T00:00:00+00:00'}]:
            with self.subTest(previous=previous):
                self.assertIsNone(observation_interval_seconds(previous, self.now))


class PaycheckPageTests(unittest.TestCase):
    midnight = datetime.datetime(2027, 1, 1, 5, tzinfo=datetime.timezone.utc)
    canonical = f'<link href="{ORIGIN}{PAYCHECK}" rel="canonical">'
    old = '<input value="2026" name="pc-year" type="radio" checked/>'
    new = '<input type="radio" name="pc-year" checked="" value="2027"/>'

    def test_rollover_at_eastern_midnight(self):
        old = self.canonical + self.old + self.new.replace('checked=""', '')
        before = self.midnight - datetime.timedelta(seconds=1)
        self.assertIsNone(PaycheckPage().error(old, before))
        self.assertIn('2027', PaycheckPage().error(old, self.midnight))
        self.assertIsNone(PaycheckPage().error(self.canonical + self.new, self.midnight))

    def test_needs_one_selected_paycheck_year_and_the_right_canonical(self):
        for body in (self.new, self.canonical + self.old + self.new,
                     self.canonical + self.new.replace('pc-year', 'other-year'),
                     self.canonical + f'<script>{self.new}</script>',
                     self.canonical + self.new + self.canonical):
            with self.subTest(body=body):
                self.assertIsNotNone(PaycheckPage().error(body, self.midnight))

    def test_indexability_in_headers_and_page(self):
        page = self.canonical + self.new + '<meta name="robots" content="index, follow">'
        self.assertIsNone(PaycheckPage().error(page, self.midnight, ['noarchive', 'OtherBot: noindex']))
        self.assertIn('indexing', PaycheckPage().error(page, self.midnight, ['googlebot:noindex']))
        self.assertIn('indexing', PaycheckPage().error(page, self.midnight, ['noindex,follow']))
        blocked = page + '<meta name="googlebot" content="NONE">'
        self.assertIn('indexing', PaycheckPage().error(blocked, self.midnight))
