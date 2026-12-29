"""A job to list the default credentials of vendors."""
from botscheduler import *
from pybots import DataRecoveryAPI, PasswordsDatabaseAPI, RouterPasswordsAPI
from pybots.core.utils.api import APIError


SOURCES = OrderedDict([("DataRecovery", DataRecoveryAPI), ("PasswordsDatabase", PasswordsDatabaseAPI),
                       ("RouterPasswords", RouterPasswordsAPI)])
USER_FIELDS = ['user', 'username', 'user-id']


class DefaultCredentialsJob(JobBase):
    info = {
        'job_class_name': "Default credentials - Vendors check",
        'criticity':      "low",
        'notes':          "This will list the publicly known default credentials of the vendors of the provided file,"
                          " to check that these were changed on your devices.",
        'arguments':      [{'type': 'file', 'description': 'Path to the list of vendors'}],
    }

    @report
    def run(self, vendors_path, **kwargs):
        vendors, found, errors = read_entries(vendors_path), OrderedDict(), OrderedDict()
        for source, cls in SOURCES.items():
            try:
                with cls() as api:
                    for vendor in vendors:
                        try:
                            entries = api.credentials(vendor)['data']
                        except APIError as e:
                            if "does not exist" in str(e):  # not in this source
                                continue
                            raise
                        for e in entries:
                            user, password = next((e[f] for f in USER_FIELDS if e.get(f)), ""), e.get('password') or ""
                            if user or password:
                                row = (e.get('name') or "", user, password)
                                found.setdefault(vendor, OrderedDict()).setdefault(row, []).append(source)
            except APIError as e:
                errors[source] = str(e)
        if len(errors) == len(SOURCES):
            raise APIError("No source responds (%s)" % ", ".join(errors.values()))
        self._data = OrderedDict((vendor, [OrderedDict([
            ('Product', name), ('User', user), ('Password', password),
            ('Source', ", ".join(OrderedDict.fromkeys(sources))),
        ]) for (name, user, password), sources in rows.items()]) for vendor, rows in found.items())
        return findings("Default credentials", self._data, errors)
