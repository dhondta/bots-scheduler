"""Profile of the organization that uses the application, for putting the results of the jobs in context."""
import re

from .vocabularies import COUNTRIES, SECTORS


FIELDS = ["name", "aliases", "domains", "sectors", "countries"]
MAX_ITEMS, MAX_LENGTH = 500, 200


def _clean(value):
    if not isinstance(value, str) or len(value) > MAX_LENGTH:
        raise ValueError("bad value '%s', should be a text of at most %d characters" % (str(value)[:50], MAX_LENGTH))
    return " ".join(value.split())


class Organization:
    """Profile, empty by default. It is only used locally, i.e. never sent to the services queried by the jobs."""
    def __init__(self):
        self.load()

    def load(self, values=None):
        """Set the profile, replacing the current one.

        :param dict values: values by field (see FIELDS) ; those that are missing are emptied
        :raises ValueError: if a value is not valid ; the profile is then not modified
        """
        values = {} if values is None else values
        if not isinstance(values, dict):
            raise ValueError("bad profile, should hold the fields: " + ", ".join(FIELDS))
        for field in values:
            if field not in FIELDS:
                raise ValueError("unknown field '%s', should be one of: %s" % (field, ", ".join(FIELDS)))
        new = {'name': _clean(values.get('name') or "")}
        for field in FIELDS[1:]:
            items = values.get(field) or []
            if not isinstance(items, list) or len(items) > MAX_ITEMS:
                raise ValueError("bad value for '%s', should be a list of at most %d items" % (field, MAX_ITEMS))
            new[field] = list(dict.fromkeys(i for i in map(_clean, items) if i))  # without the duplicates
        new['domains'] = list(dict.fromkeys(d.lower().rstrip(".") for d in new['domains']))
        for domain in new['domains']:
            if not re.match(r"^([a-z0-9_]([a-z0-9_-]*[a-z0-9])?\.)+[a-z0-9-]{2,}$", domain):
                raise ValueError("bad domain '%s', should be like example.com" % domain)
        for field, choices in [("sectors", SECTORS), ("countries", COUNTRIES)]:
            for item in new[field]:
                if item not in choices:
                    raise ValueError("bad value '%s' for '%s', should be one of the list" % (item, field))
        for field in FIELDS:
            setattr(self, field, new[field])

    def to_dict(self):
        """Get the values by field."""
        return {field: getattr(self, field) for field in FIELDS}

    @property
    def activities(self):
        """Names on Ransomware.live of the sectors of the organization ; some sectors have none."""
        return sorted({name for sector in self.sectors for name in SECTORS[sector].ransomwarelive})

    def owns(self, domain):
        """Check whether a domain is one of the organization or a subdomain of it."""
        domain = (domain or "").strip().lower().rstrip(".")
        return any(domain == d or domain.endswith("." + d) for d in self.domains)

    def is_named(self, text):
        """Check whether a text contains the name or an alias of the organization, as whole words."""
        return any(re.search(r"(?<![^\W_])%s(?![^\W_])" % re.escape(n), text or "", re.I)
                   for n in [self.name] + self.aliases if n)

    def in_sector(self, name):
        """Check whether a sector, as named by STIX, MISP or Ransomware.live, is one of the organization."""
        name = (name or "").strip().lower()
        return any(name in [s] + [n.lower() for n in SECTORS[s].ransomwarelive + SECTORS[s].misp] for s in self.sectors)

    def in_country(self, code):
        """Check whether the organization is in a country, given by its code of 2 letters."""
        return (code or "").strip().upper() in self.countries
