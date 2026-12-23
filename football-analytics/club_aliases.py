"""Club-name variants -> one canonical name. Keys/values are already normalized
(lowercase letters and spaces; 'fc', 'afc', 'football', 'club' are stripped first)."""
CLUB_ALIASES = {
    "man utd": "manchester united",
    "man united": "manchester united",
    "man city": "manchester city",
    "spurs": "tottenham hotspur",
    "tottenham": "tottenham hotspur",
    "newcastle": "newcastle united",
    "wolves": "wolverhampton wanderers",
    "wolverhampton": "wolverhampton wanderers",
    "nottm forest": "nottingham forest",
    "nottingham": "nottingham forest",
    "west ham": "west ham united",
    "brighton": "brighton and hove albion",
    "brighton hove albion": "brighton and hove albion",
    "leeds": "leeds united",
    "sunderland association": "sunderland",
}
