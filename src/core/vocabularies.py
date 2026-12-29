"""Lists of values for the profile of the organization.

- Sectors: open vocabulary "industry-sector-ov" of STIX 2.1 (https://docs.oasis-open.org/cti/stix/v2.1/), mapped to the
  sectors of Ransomware.live and to those of the galaxy "sector" of MISP (https://github.com/MISP/misp-galaxy). The values
  of MISP that are not the sector of an organization, e.g. "Activists", are left out.
- Countries: codes of ISO 3166-1 alpha-2, as recommended by STIX and used by the galaxy "country" of MISP, plus "XK" which
  is commonly used for Kosovo.
"""
from collections import namedtuple


Sector = namedtuple("Sector", ["label", "ransomwarelive", "misp"])

SECTORS = {
    'agriculture': Sector("Agriculture", ["Agriculture and Food Production"], ["Agriculture", "Food"]),
    'aerospace': Sector("Aerospace", ["Manufacturing"], ["Aerospace", "Space", "Satellite navigation"]),
    'automotive': Sector("Automotive", ["Manufacturing"], ["Automotive"]),
    'chemical': Sector("Chemical", ["Manufacturing"], ["Chemical", "Petrochemical"]),
    'commercial': Sector(
        "Commercial and professional services", ["Professional Services"],
        ["Accounting", "Consulting", "Employment", "Engineering", "Lawyers", "Legal", "Marketing",
         "Advertising", "Security Service", "Tax firm", "Trade"]),
    'communications': Sector(
        "Communications and media", ["Technology"],
        ["News - Media", "Journalist", "Publishing industry", "Social networks", "Television broadcast"]),
    'construction': Sector("Construction", ["Manufacturing", "Professional Services"], ["Construction"]),
    'defense': Sector("Defense", ["Government & Defense"], ["Defense", "Military"]),
    'education': Sector("Education", ["Education"], ["Academia - University", "Education", "Higher education"]),
    'energy': Sector("Energy", ["Energy & Utilities"], ["Electric", "Energy", "Gas", "Oil"]),
    'entertainment': Sector(
        "Entertainment", ["Hospitality"],
        ["Arts", "Casino", "Culture", "Entertainment", "Game", "Sport", "Streaming service", "Video Sharing"]),
    'financial-services': Sector(
        "Financial services", ["Financial Services"],
        ["Bank", "Cryptocurrency", "Finance", "Investment", "Payment"]),
    'government': Sector(
        "Government", ["Government & Defense"],
        ["Diplomacy", "Government, Administration", "Immigration", "Intelligence", "Justice"]),
    'emergency-services': Sector(
        "Government - Emergency services", ["Government & Defense"],
        ["Police - Law enforcement"]),
    'government-local': Sector("Government - Local", ["Government & Defense"], []),
    'government-national': Sector("Government - National", ["Government & Defense"], []),
    'government-public-services': Sector("Government - Public services", ["Government & Defense"], []),
    'government-regional': Sector("Government - Regional", ["Government & Defense"], []),
    'healthcare': Sector("Healthcare", ["Healthcare"], ["Biomedical", "Health", "Veterinary"]),
    'hospitality-leisure': Sector(
        "Hospitality and leisure", ["Hospitality"],
        ["Hospitality", "Hotels", "Restaurant", "Tourism", "Travel"]),
    'infrastructure': Sector("Infrastructure", ["Energy & Utilities", "Transportation"], ["Infrastructure"]),
    'dams': Sector("Infrastructure - Dams", ["Energy & Utilities"], []),
    'nuclear': Sector("Infrastructure - Nuclear", ["Energy & Utilities"], []),
    'water': Sector("Infrastructure - Water", ["Energy & Utilities"], ["Water"]),
    'insurance': Sector("Insurance", ["Financial Services"], ["Insurance"]),
    'manufacturing': Sector(
        "Manufacturing", ["Manufacturing"],
        ["Electronic", "Industrial", "Manufacturing", "Metal", "Semi-conductors", "Steel", "Turbine"]),
    'mining': Sector("Mining", ["Manufacturing"], ["Mining"]),
    'non-profit': Sector("Non-profit", [], ["Civil society", "NGO", "Non-profit organisation", "Think Tanks"]),
    'pharmaceuticals': Sector("Pharmaceuticals", ["Healthcare"], ["Life science", "Pharmacy"]),
    'retail': Sector("Retail", ["Retail & E-Commerce"], ["eCommerce", "Online marketplace", "Retail"]),
    'technology': Sector(
        "Technology", ["Technology"],
        ["Digital services", "High tech", "IT", "IT - Security", "Managed Services Provider", "Programming",
         "Technology"]),
    'telecommunications': Sector(
        "Telecommunications", ["Technology"],
        ["Communication equipment", "Digital infrastructure", "DNS service provider", "IT - ISP", "Telecoms"]),
    'transportation': Sector(
        "Transportation", ["Transportation"],
        ["Civil Aviation", "Logistic", "Maritime", "Railway", "Shipping", "Transport"]),
    'utilities': Sector("Utilities", ["Energy & Utilities"], ["Smart meter"]),
}

COUNTRIES = {
    'AD': "Andorra", 'AE': "United Arab Emirates", 'AF': "Afghanistan", 'AG': "Antigua and Barbuda",
    'AI': "Anguilla", 'AL': "Albania", 'AM': "Armenia", 'AO': "Angola", 'AQ': "Antarctica", 'AR': "Argentina",
    'AS': "American Samoa", 'AT': "Austria", 'AU': "Australia", 'AW': "Aruba", 'AX': "Åland Islands",
    'AZ': "Azerbaijan", 'BA': "Bosnia and Herzegovina", 'BB': "Barbados", 'BD': "Bangladesh", 'BE': "Belgium",
    'BF': "Burkina Faso", 'BG': "Bulgaria", 'BH': "Bahrain", 'BI': "Burundi", 'BJ': "Benin",
    'BL': "Saint Barthélemy", 'BM': "Bermuda", 'BN': "Brunei", 'BO': "Bolivia",
    'BQ': "Bonaire, Sint Eustatius and Saba", 'BR': "Brazil", 'BS': "Bahamas", 'BT': "Bhutan",
    'BV': "Bouvet Island", 'BW': "Botswana", 'BY': "Belarus", 'BZ': "Belize", 'CA': "Canada",
    'CC': "Cocos (Keeling) Islands", 'CD': "Congo (Democratic Republic)", 'CF': "Central African Republic",
    'CG': "Congo (Republic)", 'CH': "Switzerland", 'CI': "Côte d'Ivoire", 'CK': "Cook Islands", 'CL': "Chile",
    'CM': "Cameroon", 'CN': "China", 'CO': "Colombia", 'CR': "Costa Rica", 'CU': "Cuba", 'CV': "Cabo Verde",
    'CW': "Curaçao", 'CX': "Christmas Island", 'CY': "Cyprus", 'CZ': "Czechia", 'DE': "Germany", 'DJ': "Djibouti",
    'DK': "Denmark", 'DM': "Dominica", 'DO': "Dominican Republic", 'DZ': "Algeria", 'EC': "Ecuador",
    'EE': "Estonia", 'EG': "Egypt", 'EH': "Western Sahara", 'ER': "Eritrea", 'ES': "Spain", 'ET': "Ethiopia",
    'FI': "Finland", 'FJ': "Fiji", 'FK': "Falkland Islands", 'FM': "Micronesia", 'FO': "Faroe Islands",
    'FR': "France", 'GA': "Gabon", 'GB': "United Kingdom", 'GD': "Grenada", 'GE': "Georgia", 'GF': "French Guiana",
    'GG': "Guernsey", 'GH': "Ghana", 'GI': "Gibraltar", 'GL': "Greenland", 'GM': "Gambia", 'GN': "Guinea",
    'GP': "Guadeloupe", 'GQ': "Equatorial Guinea", 'GR': "Greece",
    'GS': "South Georgia and the South Sandwich Islands", 'GT': "Guatemala", 'GU': "Guam", 'GW': "Guinea-Bissau",
    'GY': "Guyana", 'HK': "Hong Kong", 'HM': "Heard Island and McDonald Islands", 'HN': "Honduras", 'HR': "Croatia",
    'HT': "Haiti", 'HU': "Hungary", 'ID': "Indonesia", 'IE': "Ireland", 'IL': "Israel", 'IM': "Isle of Man",
    'IN': "India", 'IO': "British Indian Ocean Territory", 'IQ': "Iraq", 'IR': "Iran", 'IS': "Iceland",
    'IT': "Italy", 'JE': "Jersey", 'JM': "Jamaica", 'JO': "Jordan", 'JP': "Japan", 'KE': "Kenya",
    'KG': "Kyrgyzstan", 'KH': "Cambodia", 'KI': "Kiribati", 'KM': "Comoros", 'KN': "Saint Kitts and Nevis",
    'KP': "North Korea", 'KR': "South Korea", 'KW': "Kuwait", 'KY': "Cayman Islands", 'KZ': "Kazakhstan",
    'LA': "Laos", 'LB': "Lebanon", 'LC': "Saint Lucia", 'LI': "Liechtenstein", 'LK': "Sri Lanka", 'LR': "Liberia",
    'LS': "Lesotho", 'LT': "Lithuania", 'LU': "Luxembourg", 'LV': "Latvia", 'LY': "Libya", 'MA': "Morocco",
    'MC': "Monaco", 'MD': "Moldova", 'ME': "Montenegro", 'MF': "Saint Martin", 'MG': "Madagascar",
    'MH': "Marshall Islands", 'MK': "North Macedonia", 'ML': "Mali", 'MM': "Myanmar", 'MN': "Mongolia",
    'MO': "Macao", 'MP': "Northern Mariana Islands", 'MQ': "Martinique", 'MR': "Mauritania", 'MS': "Montserrat",
    'MT': "Malta", 'MU': "Mauritius", 'MV': "Maldives", 'MW': "Malawi", 'MX': "Mexico", 'MY': "Malaysia",
    'MZ': "Mozambique", 'NA': "Namibia", 'NC': "New Caledonia", 'NE': "Niger", 'NF': "Norfolk Island",
    'NG': "Nigeria", 'NI': "Nicaragua", 'NL': "Netherlands", 'NO': "Norway", 'NP': "Nepal", 'NR': "Nauru",
    'NU': "Niue", 'NZ': "New Zealand", 'OM': "Oman", 'PA': "Panama", 'PE': "Peru", 'PF': "French Polynesia",
    'PG': "Papua New Guinea", 'PH': "Philippines", 'PK': "Pakistan", 'PL': "Poland",
    'PM': "Saint Pierre and Miquelon", 'PN': "Pitcairn", 'PR': "Puerto Rico", 'PS': "Palestine", 'PT': "Portugal",
    'PW': "Palau", 'PY': "Paraguay", 'QA': "Qatar", 'RE': "Réunion", 'RO': "Romania", 'RS': "Serbia",
    'RU': "Russia", 'RW': "Rwanda", 'SA': "Saudi Arabia", 'SB': "Solomon Islands", 'SC': "Seychelles",
    'SD': "Sudan", 'SE': "Sweden", 'SG': "Singapore", 'SH': "Saint Helena", 'SI': "Slovenia",
    'SJ': "Svalbard and Jan Mayen", 'SK': "Slovakia", 'SL': "Sierra Leone", 'SM': "San Marino", 'SN': "Senegal",
    'SO': "Somalia", 'SR': "Suriname", 'SS': "South Sudan", 'ST': "Sao Tome and Principe", 'SV': "El Salvador",
    'SX': "Sint Maarten", 'SY': "Syria", 'SZ': "Eswatini", 'TC': "Turks and Caicos Islands", 'TD': "Chad",
    'TF': "French Southern Territories", 'TG': "Togo", 'TH': "Thailand", 'TJ': "Tajikistan", 'TK': "Tokelau",
    'TL': "Timor-Leste", 'TM': "Turkmenistan", 'TN': "Tunisia", 'TO': "Tonga", 'TR': "Turkey",
    'TT': "Trinidad and Tobago", 'TV': "Tuvalu", 'TW': "Taiwan", 'TZ': "Tanzania", 'UA': "Ukraine", 'UG': "Uganda",
    'UM': "US Minor Outlying Islands", 'US': "United States of America", 'UY': "Uruguay", 'UZ': "Uzbekistan",
    'VA': "Vatican City", 'VC': "Saint Vincent and the Grenadines", 'VE': "Venezuela",
    'VG': "British Virgin Islands", 'VI': "US Virgin Islands", 'VN': "Vietnam", 'VU': "Vanuatu",
    'WF': "Wallis and Futuna", 'WS': "Samoa", 'XK': "Kosovo", 'YE': "Yemen", 'YT': "Mayotte", 'ZA': "South Africa",
    'ZM': "Zambia", 'ZW': "Zimbabwe",
}
