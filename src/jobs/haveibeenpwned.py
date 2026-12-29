"""A job to run a search on emails or domains using HaveIBeenPwned?."""
import os
import re
import time
from botscheduler import *
from datetime import datetime, timedelta, timezone
from html import unescape
from pybots import HaveIBeenPwnedBot, PwnedPasswordsBot
from pybots.bots.security._common import BulkMixin


class _Bot(BulkMixin, HaveIBeenPwnedBot):
    pass


def _text(description):
    # the description contains HTML links ; only keep their text
    return unescape(re.sub(r"<[^>]+>", "", description))


class HaveIBeenPwnedJob(JobBase):
    info = {
        'job_class_name': "Have I Been Pwned? - Breached domains check",
        'criticity':      "medium",
        'notes':          "This will perform a search on HaveIBeenPwned? against the provided file with a list of "
                          "emails or domains that could have been involved in recent data breaches.",
        'arguments':      [{'type': 'file', 'description': 'Path to the list of emails and/or domains'}],
    }

    @report
    def run(self, emails_domains_path, **kwargs):
        with HaveIBeenPwnedBot() as bot:
            found = bot.breaches_from_list(*read_entries(emails_domains_path))
        self._data = OrderedDict((domain, breaches) for domain, breaches in found.items() if breaches)
        if len(self._data) == 0:
            return findings("Breaches found on HaveIBeenPwned?", self._data)
        report = [Section("Breaches found on HaveIBeenPwned?")]
        for domain, breaches in self._data.items():
            report.append(Subsection(Code(escape(domain), size=20)))
            for breach in breaches:
                report.append(Title(escape(breach['Title']), "h4"))
                self.add_finding("%s - %s" % (domain, breach['Title']),
                                 details="%s: %s" % (breach['BreachDate'], ", ".join(breach['DataClasses'])))
                d = OrderedDict()
                d['Description'] = _text(breach['Description'])
                d['Breach date'] = breach['BreachDate']
                d['Date added to HIBP'] = breach['AddedDate'].split("T")[0]
                d['Compromised accounts'] = breach['PwnCount']
                d['Compromised data'] = ", ".join(breach['DataClasses'])
                flags = [k[2:].lower() for k, v in breach.items() if k.startswith("Is") and v]
                d['Flags'] = ", ".join(flags).capitalize()
                img = Image(escape(breach['LogoPath']), width="80%")
                report.append(Table([[Data(d, size=12)]], row_headers=[img], column_headers=None))
        return report


class PwnedPasswordsJob(JobBase):
    info = {
        'job_class_name': "Have I Been Pwned? - Pwned passwords check",
        'criticity':      "high",
        'notes':          "This will perform a search in the PwnedPasswords database on HaveIBeenPwned? against the "
                          "given passwords file for checking if they could have been involved in recent data breaches.",
        'arguments':      [{'type': 'file', 'description': 'Path to the list of passwords'}],
    }

    @report
    def run(self, passwords_path, **kwargs):
        with PwnedPasswordsBot() as bot:
            entries = read_entries(passwords_path)
            self._data = bot.check_from_list(*entries)
        for password in self._data:  # not named, as the findings are gathered in the risk reports
            self.add_finding("Password %d of %s" % (entries.index(password) + 1, os.path.basename(passwords_path)))
        return [Section("Pwned passwords found on HaveIBeenPwned?"), List(*map(escape, self._data))]


class NewBreachesJob(JobBase):
    info = {
        'job_class_name': "Have I Been Pwned? - New breaches",
        'criticity':      "info",
        'notes':          "This will list the data breaches added to HaveIBeenPwned? during the last days, for all "
                          "the websites. The number of days should cover the time between two executions, e.g. 1 for "
                          "a daily job.",
        'arguments':      [{'type': 'range', 'description': 'Number of days', 'min': 1, 'max': 90}],
    }

    @report
    def run(self, days, **kwargs):
        start = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
        with HaveIBeenPwnedBot() as bot:
            self._data = [b for b in bot.breaches() if b['AddedDate'] >= start]
        for b in sorted(self._data, key=lambda b: b['AddedDate'], reverse=True):
            ours = organization.owns(b['Domain'])
            self.add_finding(b['Title'], "critical" if ours else None, "%sDomain: %s, Breach date: %s, Data: %s" % (
                "Your organization, " if ours else "", b['Domain'], b['BreachDate'], ", ".join(b['DataClasses'])))
        return findings("New breaches on HaveIBeenPwned?", [OrderedDict([
            ('Breach', b['Title']), ('Domain', b['Domain']), ('Breach date', b['BreachDate']),
            ('Added', b['AddedDate'].split("T")[0]), ('Accounts', b['PwnCount']),
            ('Compromised data', ", ".join(b['DataClasses'])), ('Description', _text(b['Description'])),
        ]) for b in sorted(self._data, key=lambda b: b['AddedDate'], reverse=True)])


class PwnedAccountsJob(JobBase):
    delay = 6  # seconds, as the cheapest subscription only allows 10 requests per minute

    info = {
        'job_class_name': "Have I Been Pwned? - Breached accounts check",
        'criticity':      "high",
        'notes':          "This will search for the data breaches and pastes that contain the email addresses of the "
                          "provided file. You must specify an API key (paid). It takes 12 seconds per address, because "
                          "of the rate limit of the service.",
        'arguments':      [{'type': 'string', 'description': 'Have I Been Pwned API key'},
                           {'type': 'file', 'description': 'Path to the list of emails'}],
    }

    @report
    def run(self, api_key, emails_path, **kwargs):
        def _check(email):
            breaches = bot.breachedaccount(email, truncate_response=False) or []
            time.sleep(self.delay)
            pastes = bot.pasteaccount(email) or []
            time.sleep(self.delay)
            d = OrderedDict()
            if breaches:
                d['Breaches'] = [OrderedDict([
                    ('Breach', b['Title']), ('Breach date', b['BreachDate']),
                    ('Compromised data', ", ".join(b['DataClasses'])),
                ]) for b in sorted(breaches, key=lambda b: b['BreachDate'], reverse=True)]
            if pastes:
                d['Pastes'] = [OrderedDict([(k, p.get(k)) for k in ['Source', 'Id', 'Title', 'Date']]) for p in pastes]
            return d
        with _Bot(api_key) as bot:
            self._data = bot._bulk(_check, read_entries(emails_path))
            errors = bot.errors
        return findings("Breached accounts found on HaveIBeenPwned?", self._data, errors)
