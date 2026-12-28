"""A job to run a search on emails or domains using HaveIBeenPwned?."""
import re
from botscheduler import *
from html import unescape
from pybots import HaveIBeenPwnedBot, PwnedPasswordsBot


class HaveIBeenPwnedJob(JobBase):
    info = {
        'job_class_name': "Have I Been Pwned? - Breached domains check",
        'notes':          "This will perform a search on HaveIBeenPwned? against the provided file with a list of "
                          "emails or domains that could have been involved in recent data breaches.",
        'arguments':      [{'type': 'file', 'description': 'Path to the list of emails and/or domains'}],
    }

    @report
    def run(self, emails_domains_path, **kwargs):
        with HaveIBeenPwnedBot() as bot:
            self._data = bot.breaches_from_list(*read_entries(emails_domains_path))
        report = [Section("Breaches found on HaveIBeenPwned?")]
        for domain, breaches in self._data.items():
            report.append(Subsection(Code(escape(domain), size=20)))
            for breach in breaches:
                report.append(Title(escape(breach['Title']), "h4"))
                d = OrderedDict()
                # the description contains HTML links ; only keep their text
                d['Description'] = unescape(re.sub(r"<[^>]+>", "", breach['Description']))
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
        'notes':          "This will perform a search in the PwnedPasswords database on HaveIBeenPwned? against the "
                          "given passwords file for checking if they could have been involved in recent data breaches.",
        'arguments':      [{'type': 'file', 'description': 'Path to the list of passwords'}],
    }

    @report
    def run(self, passwords_path, **kwargs):
        with PwnedPasswordsBot() as bot:
            self._data = bot.check_from_list(*read_entries(passwords_path))
        return [Section("Pwned passwords found on HaveIBeenPwned?"), List(*map(escape, self._data))]

