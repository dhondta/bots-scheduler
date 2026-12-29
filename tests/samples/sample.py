"""Jobs used by the tests."""
from botscheduler import *


class Parent(JobBase):
    info = {'job_class_name': "Sample", 'arguments': [{'type': 'file', 'description': 'Data file'},
                                                      {'type': 'string', 'description': 'Text'}]}


class EntriesJob(Parent):
    @report
    def run(self, path, text, **kwargs):
        return Section("Entries"), List(*map(escape, read_entries(path) + [text]))


class FailingJob(Parent):
    @report
    def run(self, *args, **kwargs):
        raise ValueError("<b>failed</b>")


class FindingsJob(JobBase):
    info = {'job_class_name': "Findings", 'criticity': "high",
            'arguments': [{'type': 'string', 'description': 'Found'}, {'type': 'string', 'description': 'Criticity'}]}

    @report
    def run(self, found, criticity="", **kwargs):
        for title in found.split():
            self.add_finding(title, criticity or None, "<details>")
        return findings("Findings", found.split(), {'other': "unreachable"})


class TokensJob(JobBase):
    info = {'job_class_name': "Tokens", 'arguments': [{'type': 'list', 'description': 'Tokens'}],
            'report_title': "Tokens"}

    @report
    def run(self, *args, **kwargs):
        return (Code("|".join(args)), )
