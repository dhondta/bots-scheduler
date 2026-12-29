# Your organization

A profile of your organization puts the results of the jobs in context, e.g. by highlighting a ransomware attack in your sector. Fill it in the *Settings* section of the Web interface, then click on *Save*: it applies from the next execution of the jobs, without restarting the server.

<p align="center"><img src="img/ui_settings.png" alt="Settings of the organization"></p>

## Fields

All the fields are optional:

Field | Values | Effect
--- | --- | ---
Name | text | title of the [risk reports](jobs/risk.md#the-report) and subject of their emails ; your organization is recognized among the victims of ransomware
Other names | texts, one per line, e.g. brands or subsidiaries | recognized among the victims of ransomware
Domains | domains, one per line, without `www` | your domains are recognized among the new breaches and the victims of ransomware, and left out of the lookalike domains
Sectors of activity | [list](#sectors) | the victims of ransomware with the same sector are highlighted ; needed by the job [*New victims of your sector*](jobs/threats.md#ransomwarelive-new-victims-of-your-sector)
Countries | list | the victims of ransomware with the same sector **and** country get a higher criticity

The changes are recorded in the logs, with the user who made them. They can also be made with the [REST API](api.md#organization).

!!! note "Privacy"
    
    The profile is only compared with the results on the server. It is never sent to the services queried by the jobs, but the reports and the emails show it to their readers.
    
    Choose names that are specific enough: a victim is considered as yours when its name contains one of them as whole words.

## Lists of values

The name, the other names and the domains are yours, hence are free. The other fields use standard lists, so that the profile can be exchanged with other tools:

Field | List | Same list in MISP
--- | --- | ---
Sectors of activity | open vocabulary `industry-sector-ov` of [STIX 2.1](https://docs.oasis-open.org/cti/stix/v2.1/os/stix-v2.1-os.html) | no, mapped to the galaxy [`sector`](https://github.com/MISP/misp-galaxy/blob/main/clusters/sector.json)
Countries | codes of ISO 3166-1 alpha-2, recommended by STIX, and `XK` for Kosovo | yes, galaxy [`country`](https://github.com/MISP/misp-galaxy/blob/main/clusters/country.json)

### Sectors

When choosing a sector, you can also type its name in MISP: *Bank* finds *Financial services*. The values of MISP that are not the sector of an organization, e.g. *Activists* or *Unknown*, are not available.

Ransomware.live has its own list, with fewer sectors. The last column tells which ones are compared with yours, so expect victims from neighbouring sectors: *Insurance* also gives the banks. Its sectors are assigned automatically and are sometimes wrong.

Sector | STIX | MISP | Ransomware.live
--- | --- | --- | ---
Agriculture | `agriculture` | Agriculture, Food | Agriculture and Food Production
Aerospace | `aerospace` | Aerospace, Space, Satellite navigation | Manufacturing
Automotive | `automotive` | Automotive | Manufacturing
Chemical | `chemical` | Chemical, Petrochemical | Manufacturing
Commercial and professional services | `commercial` | Accounting, Consulting, Employment, Engineering, Lawyers, Legal, Marketing, Advertising, Security Service, Tax firm, Trade | Professional Services
Communications and media | `communications` | News - Media, Journalist, Publishing industry, Social networks, Television broadcast | Technology
Construction | `construction` | Construction | Manufacturing, Professional Services
Defense | `defense` | Defense, Military | Government & Defense
Education | `education` | Academia - University, Education, Higher education | Education
Energy | `energy` | Electric, Energy, Gas, Oil | Energy & Utilities
Entertainment | `entertainment` | Arts, Casino, Culture, Entertainment, Game, Sport, Streaming service, Video Sharing | Hospitality
Financial services | `financial-services` | Bank, Cryptocurrency, Finance, Investment, Payment | Financial Services
Government | `government` | Diplomacy, Government, Administration, Immigration, Intelligence, Justice | Government & Defense
Government - Emergency services | `emergency-services` | Police - Law enforcement | Government & Defense
Government - Local | `government-local` | &nbsp; | Government & Defense
Government - National | `government-national` | &nbsp; | Government & Defense
Government - Public services | `government-public-services` | &nbsp; | Government & Defense
Government - Regional | `government-regional` | &nbsp; | Government & Defense
Healthcare | `healthcare` | Biomedical, Health, Veterinary | Healthcare
Hospitality and leisure | `hospitality-leisure` | Hospitality, Hotels, Restaurant, Tourism, Travel | Hospitality
Infrastructure | `infrastructure` | Infrastructure | Energy & Utilities, Transportation
Infrastructure - Dams | `dams` | &nbsp; | Energy & Utilities
Infrastructure - Nuclear | `nuclear` | &nbsp; | Energy & Utilities
Infrastructure - Water | `water` | Water | Energy & Utilities
Insurance | `insurance` | Insurance | Financial Services
Manufacturing | `manufacturing` | Electronic, Industrial, Manufacturing, Metal, Semi-conductors, Steel, Turbine | Manufacturing
Mining | `mining` | Mining | Manufacturing
Non-profit | `non-profit` | Civil society, NGO, Non-profit organisation, Think Tanks | none
Pharmaceuticals | `pharmaceuticals` | Life science, Pharmacy | Healthcare
Retail | `retail` | eCommerce, Online marketplace, Retail | Retail & E-Commerce
Technology | `technology` | Digital services, High tech, IT, IT - Security, Managed Services Provider, Programming, Technology | Technology
Telecommunications | `telecommunications` | Communication equipment, Digital infrastructure, DNS service provider, IT - ISP, Telecoms | Technology
Transportation | `transportation` | Civil Aviation, Logistic, Maritime, Railway, Shipping, Transport | Transportation
Utilities | `utilities` | Smart meter | Energy & Utilities
