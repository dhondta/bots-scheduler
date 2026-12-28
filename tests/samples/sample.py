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


class TokensJob(JobBase):
    info = {'job_class_name': "Tokens", 'arguments': [{'type': 'list', 'description': 'Tokens'}],
            'report_title': "Tokens"}

    @report
    def run(self, *args, **kwargs):
        return (Code("|".join(args)), )
