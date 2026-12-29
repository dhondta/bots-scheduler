"""Profile of the organization that uses the application, for putting the results of the jobs in context."""
import re


# sectors of activity, with their names on Ransomware.live
SECTORS = {
    'agriculture':           "Agriculture and Food Production",
    'education':             "Education",
    'energy':                "Energy & Utilities",
    'financial-services':    "Financial Services",
    'government':            "Government & Defense",
    'healthcare':            "Healthcare",
    'hospitality':           "Hospitality",
    'manufacturing':         "Manufacturing",
    'professional-services': "Professional Services",
    'retail':                "Retail & E-Commerce",
    'technology':            "Technology",
    'transportation':        "Transportation",
}
FIELDS = ["name", "aliases", "domains", "sectors", "countries"]


class Organization:
    """Profile, empty by default. It is only used locally, i.e. never sent to the services queried by the jobs."""
    def __init__(self):
        self.load()

    def load(self, config=None, section="organization"):
        """Set the profile from a configuration.

        :param config:      ConfigParser instance ; the profile is reset if None
        :param str section: section of the configuration
        :raises ValueError: if a value is not valid ; the profile is then not modified
        """
        values = {}
        if config is not None and config.has_section(section):
            values = dict(config.items(section, raw=True))  # raw=True: no interpolation, as a name can contain "%"
            unknown = [k for k in values if k not in FIELDS and k not in config.defaults()]
            if unknown:
                raise ValueError("unknown field '%s', should be one of: %s" % (unknown[0], ", ".join(FIELDS)))
        split = lambda field: [v.strip() for v in re.split(r"[,\n]", values.get(field) or "") if v.strip()]
        domains = [d.lower().rstrip(".") for d in split("domains")]
        sectors, countries = [s.lower() for s in split("sectors")], [c.upper() for c in split("countries")]
        for domain in domains:
            if not re.match(r"^([a-z0-9_]([a-z0-9_-]*[a-z0-9])?\.)+[a-z0-9-]{2,}$", domain):
                raise ValueError("bad domain '%s', should be like example.com" % domain)
        for sector in sectors:
            if sector not in SECTORS:
                raise ValueError("bad sector '%s', should be one of: %s" % (sector, ", ".join(SECTORS)))
        for country in countries:
            if not re.match(r"^[A-Z]{2}$", country):
                raise ValueError("bad country '%s', should be a code of 2 letters, e.g. BE" % country)
        self.name, self.aliases = " ".join((values.get("name") or "").split()), split("aliases")
        self.domains, self.sectors, self.countries = domains, sectors, countries

    def owns(self, domain):
        """Check whether a domain is one of the organization or a subdomain of it."""
        domain = (domain or "").strip().lower().rstrip(".")
        return any(domain == d or domain.endswith("." + d) for d in self.domains)

    def is_named(self, text):
        """Check whether a text contains the name or an alias of the organization, as whole words."""
        return any(re.search(r"(?<![^\W_])%s(?![^\W_])" % re.escape(n), text or "", re.I)
                   for n in [self.name] + self.aliases if n)

    def in_sector(self, activity):
        """Check whether a sector, either as in SECTORS or as named by Ransomware.live, is one of the organization."""
        return any((activity or "").strip().lower() in [s, SECTORS[s].lower()] for s in self.sectors)

    def in_country(self, code):
        """Check whether the organization is in a country, given by its code of 2 letters."""
        return (code or "").strip().upper() in self.countries
