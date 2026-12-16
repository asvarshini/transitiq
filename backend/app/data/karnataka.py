"""Karnataka gazetteer and DEMO transport network for TRANSITIQ.

All transport routes in this file are clearly labelled DEMO SAMPLE DATA.
They are simplified, hand-built examples for the hackathon and are NOT real
schedules, fares or accessibility verification from any transport operator.
"""
from __future__ import annotations

import math
import re
from datetime import datetime, timezone

DEMO_SOURCE = "demo_sample"
DEMO_LABEL = "Demo sample data (not real-time)"


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def town_id(name: str) -> str:
    return "town-" + slug(name)


def lm_id(name: str) -> str:
    return "lm-" + slug(name)


def metro_id(name: str) -> str:
    return "metro-" + slug(name)


# name, district, lat, lon
TOWNS = [
    ("Bengaluru", "Bengaluru Urban", 12.9716, 77.5946),
    ("Nelamangala", "Bengaluru Rural", 13.0996, 77.3937),
    ("Doddaballapur", "Bengaluru Rural", 13.2921, 77.5386),
    ("Devanahalli", "Bengaluru Rural", 13.2437, 77.7130),
    ("Hoskote", "Bengaluru Rural", 13.0706, 77.7985),
    ("Anekal", "Bengaluru Urban", 12.7110, 77.6960),
    ("Yelahanka", "Bengaluru Urban", 13.1007, 77.5963),
    ("Kengeri", "Bengaluru Urban", 12.9080, 77.4820),
    ("Ramanagara", "Ramanagara", 12.7111, 77.2800),
    ("Channapatna", "Ramanagara", 12.6514, 77.2066),
    ("Kanakapura", "Ramanagara", 12.5500, 77.4200),
    ("Magadi", "Ramanagara", 12.9600, 77.2300),
    ("Bidadi", "Ramanagara", 12.8100, 77.3800),
    ("Tumakuru", "Tumakuru", 13.3392, 77.1140),
    ("Gubbi", "Tumakuru", 13.3100, 76.9400),
    ("Tiptur", "Tumakuru", 13.2615, 76.4779),
    ("Sira", "Tumakuru", 13.7418, 76.9047),
    ("Madhugiri", "Tumakuru", 13.6600, 77.2100),
    ("Koratagere", "Tumakuru", 13.5200, 77.2300),
    ("Pavagada", "Tumakuru", 14.1000, 77.2800),
    ("Kunigal", "Tumakuru", 13.0200, 77.0300),
    ("Chikkanayakanahalli", "Tumakuru", 13.4200, 76.6200),
    ("Kolar", "Kolar", 13.1357, 78.1325),
    ("Chikkaballapur", "Chikkaballapur", 13.4355, 77.7315),
    ("Chintamani", "Chikkaballapur", 13.4000, 78.0500),
    ("Gauribidanur", "Chikkaballapur", 13.6100, 77.5200),
    ("Bagepalli", "Chikkaballapur", 13.7800, 77.7900),
    ("Sidlaghatta", "Chikkaballapur", 13.3900, 77.8600),
    ("Bangarapet", "Kolar", 12.9900, 78.1800),
    ("Malur", "Kolar", 13.0000, 77.9400),
    ("Mulbagal", "Kolar", 13.1600, 78.3900),
    ("Srinivaspur", "Kolar", 13.3400, 78.2200),
    ("KGF", "Kolar", 12.9600, 78.2600),
    ("Mandya", "Mandya", 12.5226, 76.8954),
    ("Maddur", "Mandya", 12.5856, 77.0431),
    ("Malavalli", "Mandya", 12.3800, 77.0600),
    ("Pandavapura", "Mandya", 12.4700, 76.6600),
    ("Srirangapatna", "Mandya", 12.4181, 76.6947),
    ("Nagamangala", "Mandya", 12.8200, 76.7500),
    ("KR Pete", "Mandya", 12.7100, 76.4900),
    ("Mysuru", "Mysuru", 12.2958, 76.6394),
    ("Nanjangud", "Mysuru", 12.1188, 76.6830),
    ("Hunsur", "Mysuru", 12.3073, 76.2880),
    ("Piriyapatna", "Mysuru", 12.3400, 76.0800),
    ("KR Nagar", "Mysuru", 12.4300, 76.3800),
    ("HD Kote", "Mysuru", 12.0900, 76.5600),
    ("T Narasipura", "Mysuru", 12.2100, 76.9000),
    ("Chamarajanagar", "Chamarajanagar", 11.9260, 76.9400),
    ("Gundlupet", "Chamarajanagar", 11.8100, 76.6900),
    ("Kollegal", "Chamarajanagar", 12.1500, 77.1100),
    ("Yelandur", "Chamarajanagar", 12.0600, 77.0300),
    ("Hassan", "Hassan", 13.0072, 76.0962),
    ("Belur", "Hassan", 13.1600, 75.8600),
    ("Halebeedu", "Hassan", 13.2100, 75.9900),
    ("Arkalgud", "Hassan", 12.7700, 76.2600),
    ("Channarayapatna", "Hassan", 12.9000, 76.3900),
    ("Holenarasipura", "Hassan", 12.7800, 76.2400),
    ("Sakleshpur", "Hassan", 12.9431, 75.7850),
    ("Alur", "Hassan", 12.9800, 75.9800),
    ("Madikeri", "Kodagu", 12.4244, 75.7382),
    ("Virajpet", "Kodagu", 12.1900, 75.8000),
    ("Somwarpet", "Kodagu", 12.5100, 75.8300),
    ("Kushalnagar", "Kodagu", 12.4600, 75.9600),
    ("Mangaluru", "Dakshina Kannada", 12.9141, 74.8560),
    ("Bantwal", "Dakshina Kannada", 12.8920, 75.0350),
    ("Puttur", "Dakshina Kannada", 12.7646, 75.2016),
    ("Sullia", "Dakshina Kannada", 12.5600, 75.3900),
    ("Belthangady", "Dakshina Kannada", 12.9800, 75.2700),
    ("Moodbidri", "Dakshina Kannada", 13.0600, 74.9900),
    ("Udupi", "Udupi", 13.3409, 74.7421),
    ("Manipal", "Udupi", 13.3400, 74.7900),
    ("Karkala", "Udupi", 13.2000, 74.9900),
    ("Kundapura", "Udupi", 13.6266, 74.6912),
    ("Byndoor", "Udupi", 13.8700, 74.6300),
    ("Shivamogga", "Shivamogga", 13.9299, 75.5681),
    ("Bhadravati", "Shivamogga", 13.8400, 75.7050),
    ("Tarikere", "Shivamogga", 13.7100, 75.8100),
    ("Sagara", "Shivamogga", 14.1667, 75.0333),
    ("Shikaripura", "Shivamogga", 14.2700, 75.3500),
    ("Soraba", "Shivamogga", 14.3800, 75.1000),
    ("Hosanagara", "Shivamogga", 13.9200, 75.0600),
    ("Thirthahalli", "Shivamogga", 13.6900, 75.2400),
    ("Chikkamagaluru", "Chikkamagaluru", 13.3161, 75.7720),
    ("Kadur", "Chikkamagaluru", 13.5500, 76.0100),
    ("Birur", "Chikkamagaluru", 13.6200, 75.9700),
    ("Mudigere", "Chikkamagaluru", 13.1300, 75.6400),
    ("Koppa", "Chikkamagaluru", 13.5300, 75.3600),
    ("Sringeri", "Chikkamagaluru", 13.4200, 75.2500),
    ("Karwar", "Uttara Kannada", 14.8135, 74.1297),
    ("Ankola", "Uttara Kannada", 14.6610, 74.3060),
    ("Kumta", "Uttara Kannada", 14.4284, 74.4185),
    ("Honnavar", "Uttara Kannada", 14.2810, 74.4450),
    ("Bhatkal", "Uttara Kannada", 13.9853, 74.5551),
    ("Sirsi", "Uttara Kannada", 14.6196, 74.8350),
    ("Yellapur", "Uttara Kannada", 14.9667, 74.7167),
    ("Dandeli", "Uttara Kannada", 15.2500, 74.6167),
    ("Haliyal", "Uttara Kannada", 15.3300, 74.7600),
    ("Mundgod", "Uttara Kannada", 14.9700, 75.0300),
    ("Dharwad", "Dharwad", 15.4589, 75.0078),
    ("Hubballi", "Dharwad", 15.3647, 75.1240),
    ("Navalgund", "Dharwad", 15.5580, 75.3650),
    ("Kalghatgi", "Dharwad", 15.1833, 74.9667),
    ("Kundgol", "Dharwad", 15.2500, 75.2500),
    ("Gadag", "Gadag", 15.4167, 75.6167),
    ("Ron", "Gadag", 15.7000, 75.7300),
    ("Nargund", "Gadag", 15.7200, 75.3800),
    ("Mundargi", "Gadag", 15.2000, 75.8800),
    ("Gajendragad", "Gadag", 15.7000, 75.5500),
    ("Haveri", "Haveri", 14.7935, 75.4046),
    ("Ranebennur", "Haveri", 14.6155, 75.6230),
    ("Hirekerur", "Haveri", 14.4500, 75.6200),
    ("Byadgi", "Haveri", 14.6833, 75.4833),
    ("Hangal", "Haveri", 14.7700, 75.1200),
    ("Savanur", "Haveri", 14.9730, 75.3350),
    ("Shiggaon", "Haveri", 14.9940, 75.2280),
    ("Belagavi", "Belagavi", 15.8497, 74.4977),
    ("Gokak", "Belagavi", 16.1667, 74.8333),
    ("Chikodi", "Belagavi", 16.4333, 74.6000),
    ("Nipani", "Belagavi", 16.4000, 74.3833),
    ("Athani", "Belagavi", 16.7333, 75.0667),
    ("Bailhongal", "Belagavi", 15.8167, 74.8667),
    ("Khanapur", "Belagavi", 15.6333, 74.5167),
    ("Ramdurg", "Belagavi", 15.9500, 75.2900),
    ("Saundatti", "Belagavi", 15.7700, 75.1200),
    ("Hukkeri", "Belagavi", 16.2300, 74.6000),
    ("Sankeshwar", "Belagavi", 16.2600, 74.4800),
    ("Kittur", "Belagavi", 15.6000, 74.7900),
    ("Bagalkot", "Bagalkot", 16.1691, 75.6615),
    ("Badami", "Bagalkot", 15.9200, 75.6800),
    ("Ilkal", "Bagalkot", 15.9600, 76.1200),
    ("Hungund", "Bagalkot", 16.0600, 76.0600),
    ("Bilgi", "Bagalkot", 16.3500, 75.6200),
    ("Mudhol", "Bagalkot", 16.3333, 75.2833),
    ("Jamkhandi", "Bagalkot", 16.5167, 75.2833),
    ("Vijayapura", "Vijayapura", 16.8302, 75.7100),
    ("Indi", "Vijayapura", 17.1700, 75.9500),
    ("Sindagi", "Vijayapura", 16.9200, 76.2300),
    ("Muddebihal", "Vijayapura", 16.3400, 76.1400),
    ("Kalaburagi", "Kalaburagi", 17.3297, 76.8343),
    ("Afzalpur", "Kalaburagi", 17.1900, 76.2800),
    ("Chittapur", "Kalaburagi", 17.0700, 76.8700),
    ("Sedam", "Kalaburagi", 17.1800, 77.2800),
    ("Jevargi", "Kalaburagi", 16.9800, 76.7700),
    ("Yadgir", "Yadgir", 16.7700, 77.1377),
    ("Shahapur", "Yadgir", 16.7000, 76.8400),
    ("Shorapur", "Yadgir", 16.5200, 76.7600),
    ("Bidar", "Bidar", 17.9104, 77.5199),
    ("Basavakalyan", "Bidar", 17.8700, 76.9500),
    ("Humnabad", "Bidar", 17.7700, 77.1300),
    ("Bhalki", "Bidar", 17.9800, 77.2100),
    ("Aurad", "Bidar", 18.2500, 77.4300),
    ("Raichur", "Raichur", 16.2076, 77.3463),
    ("Manvi", "Raichur", 15.9900, 77.0500),
    ("Sindhanur", "Raichur", 15.7900, 77.1600),
    ("Lingasugur", "Raichur", 16.1600, 76.5200),
    ("Devadurga", "Raichur", 16.4200, 76.9300),
    ("Koppal", "Koppal", 15.3451, 76.1548),
    ("Gangavathi", "Koppal", 15.4300, 76.5300),
    ("Kushtagi", "Koppal", 15.9600, 76.1900),
    ("Yelburga", "Koppal", 15.6200, 76.0100),
    ("Ballari", "Ballari", 15.1394, 76.9214),
    ("Hosapete", "Vijayanagara", 15.2689, 76.3909),
    ("Hampi", "Vijayanagara", 15.3350, 76.4600),
    ("Siruguppa", "Ballari", 15.6300, 76.8900),
    ("Sandur", "Ballari", 15.1000, 76.5500),
    ("Kudligi", "Vijayanagara", 14.9000, 76.3800),
    ("Davanagere", "Davanagere", 14.4644, 75.9218),
    ("Harihar", "Davanagere", 14.5129, 75.8060),
    ("Chitradurga", "Chitradurga", 14.2251, 76.3980),
    ("Challakere", "Chitradurga", 14.3167, 76.6500),
    ("Hiriyur", "Chitradurga", 13.9436, 76.6175),
    ("Holalkere", "Chitradurga", 14.0400, 76.1800),
    ("Hosadurga", "Chitradurga", 13.8000, 76.2800),
]

ALIASES = {
    "Bengaluru": ["bangalore", "blr", "bengaluru city"],
    "Mysuru": ["mysore"],
    "Mangaluru": ["mangalore"],
    "Hubballi": ["hubli"],
    "Belagavi": ["belgaum"],
    "Kalaburagi": ["gulbarga"],
    "Vijayapura": ["bijapur"],
    "Shivamogga": ["shimoga"],
    "Tumakuru": ["tumkur"],
    "Chikkamagaluru": ["chikmagalur"],
    "Davanagere": ["davangere"],
    "Chamarajanagar": ["chamarajnagar"],
    "Ballari": ["bellary"],
    "Hosapete": ["hospet"],
    "Chikkaballapur": ["chikballapur"],
    "Madikeri": ["coorg", "kodagu"],
    "Karwar": ["uttara kannada"],
    "Mangaluru ": [],
    "Hassan ": [],
    "Kolar ": [],
    "Dharwad": ["dharwad city"],
    "Kundgol ": [],
    "KR Pete": ["krishnarajpet", "krishnarajapete"],
    "KR Nagar": ["krishnarajanagara"],
    "HD Kote": ["heggadadevanakote", "hd kote"],
    "T Narasipura": ["tirumakudal narasipura", "tnarasipura"],
    "KGF": ["kolar gold fields", "kolar gold field"],
}

# name, city, district, lat, lon, accessibility, facilities, aliases
LANDMARKS = [
    ("Majestic (Kempegowda Bus Station)", "Bengaluru", "Bengaluru Urban", 12.9775, 77.5720,
     "verified_accessible", ["lift", "ramp", "accessible_toilet", "tactile_paving"],
     ["majestic", "kempegowda bus station", "ksr city", "majestic bus stand"]),
    ("MG Road", "Bengaluru", "Bengaluru Urban", 12.9757, 77.6060,
     "unknown", [], ["mg road"]),
    ("Indiranagar", "Bengaluru", "Bengaluru Urban", 12.9784, 77.6408,
     "unknown", [], ["indira nagar"]),
    ("Jayanagar", "Bengaluru", "Bengaluru Urban", 12.9308, 77.5838,
     "unknown", [], ["jaya nagar"]),
    ("Whitefield", "Bengaluru", "Bengaluru Urban", 12.9900, 77.7580,
     "verified_accessible", ["ramp"], ["white field", "itpl", "kadugodi"]),
    ("Electronic City", "Bengaluru", "Bengaluru Urban", 12.8399, 77.6770,
     "unknown", [], ["e-city", "electronic city phase 1"]),
    ("Hebbal", "Bengaluru", "Bengaluru Urban", 13.0358, 77.5970,
     "unknown", [], ["hebbal flyover"]),
    ("Yeshwanthpur", "Bengaluru", "Bengaluru Urban", 13.0280, 77.5540,
     "verified_accessible", ["lift", "ramp"], ["yeshwanthpur", "yeshwantpur"]),
    ("Kempegowda International Airport", "Bengaluru", "Bengaluru Rural", 13.1986, 77.7066,
     "verified_accessible", ["lift", "ramp", "accessible_toilet", "tactile_paving"],
     ["airport", "blr airport", "kempegowda airport", "kial"]),
    ("Banashankari", "Bengaluru", "Bengaluru Urban", 12.9250, 77.5460,
     "unknown", [], ["bhanashankari"]),
    ("Shivajinagar", "Bengaluru", "Bengaluru Urban", 12.9857, 77.6040,
     "unknown", [], ["shivaji nagar"]),
    ("KR Market", "Bengaluru", "Bengaluru Urban", 12.9590, 77.5750,
     "unknown", [], ["kr market", "city market"]),
    ("Madiwala", "Bengaluru", "Bengaluru Urban", 12.9220, 77.6180,
     "unknown", [], ["madiwala market"]),
    ("Lalbagh", "Bengaluru", "Bengaluru Urban", 12.9507, 77.5848,
     "verified_accessible", ["ramp"], ["lal bagh", "lalbagh botanical garden"]),
    ("Cubbon Park", "Bengaluru", "Bengaluru Urban", 12.9760, 77.5950,
     "unknown", [], ["cubbon park"]),
    ("Rajajinagar", "Bengaluru", "Bengaluru Urban", 12.9910, 77.5560,
     "unknown", [], ["raja ji nagar"]),
    ("Mysuru Palace", "Mysuru", "Mysuru", 12.3052, 76.6551,
     "verified_accessible", ["ramp"], ["mysore palace", "amathya palace", "palace"]),
    ("Mysuru City Railway Station", "Mysuru", "Mysuru", 12.3075, 76.6424,
     "verified_accessible", ["ramp", "accessible_toilet"], ["mysore railway station", "mysuru station"]),
    ("Mysuru City Bus Stand", "Mysuru", "Mysuru", 12.3070, 76.6520,
     "verified_accessible", ["lift", "ramp", "accessible_toilet"], ["mysuru bus stand", "mysore bus stand", "ksrtc mysuru"]),
    ("Mysuru Zoo", "Mysuru", "Mysuru", 12.3010, 76.6670,
     "verified_accessible", ["ramp"], ["mysore zoo"]),
    ("Chamundi Hills", "Mysuru", "Mysuru", 12.2720, 76.6700,
     "verified_inaccessible", [], ["chamundi hill", "chamundeshwari", "chamundi betta"]),
    ("Mangaluru Central Railway Station", "Mangaluru", "Dakshina Kannada", 12.8640, 74.8430,
     "verified_accessible", ["lift", "ramp"], ["mangalore central", "mangaluru central"]),
    ("Mangaluru Hampankatta", "Mangaluru", "Dakshina Kannada", 12.8690, 74.8430,
     "unknown", [], ["hampankatta"]),
    ("Mangaluru KSRTC Bus Stand (Bejai)", "Mangaluru", "Dakshina Kannada", 12.8900, 74.8430,
     "verified_accessible", ["ramp", "accessible_toilet"], ["mangalore bus stand", "bejai"]),
    ("Mangaluru Kadri", "Mangaluru", "Dakshina Kannada", 12.8800, 74.8600,
     "unknown", [], ["kadri park"]),
    ("Panambur Beach", "Mangaluru", "Dakshina Kannada", 12.9400, 74.8000,
     "unknown", [], ["panambur"]),
    ("Hubballi Railway Station", "Hubballi", "Dharwad", 15.3520, 75.1350,
     "verified_accessible", ["ramp"], ["hubli railway station", "hubballi junction"]),
    ("Hubballi Old Bus Stand", "Hubballi", "Dharwad", 15.3600, 75.1250,
     "verified_accessible", ["ramp", "accessible_toilet"], ["hubli bus stand", "hubballi cbt"]),
    ("Dharwad CBT", "Dharwad", "Dharwad", 15.4550, 75.0100,
     "verified_accessible", ["ramp"], ["dharwad bus stand", "dharwad cbt"]),
    ("Udupi Bus Stand", "Udupi", "Udupi", 13.3380, 74.7460,
     "verified_accessible", ["ramp"], ["udupi bus stand", "ksrtc udupi"]),
    ("Udupi Railway Station", "Udupi", "Udupi", 13.3290, 74.7350,
     "verified_accessible", ["ramp"], ["udupi station"]),
    ("Malpe Beach", "Udupi", "Udupi", 13.3500, 74.7050,
     "unknown", [], ["malpe"]),
    ("Belagavi Railway Station", "Belagavi", "Belagavi", 15.8420, 74.5040,
     "verified_accessible", ["lift", "ramp"], ["belgaum railway station"]),
    ("Belagavi CBT", "Belagavi", "Belagavi", 15.8490, 74.5020,
     "verified_accessible", ["ramp", "accessible_toilet"], ["belagavi bus stand", "belgaum bus stand"]),
]

# name, lat, lon
PURPLE_LINE = [
    ("Challaghatta", 12.8930, 77.4610),
    ("Kengeri", 12.9080, 77.4820),
    ("Rajarajeshwari Nagar", 12.9210, 77.5010),
    ("Mysuru Road", 12.9460, 77.5250),
    ("Vijayanagar", 12.9690, 77.5350),
    ("City Railway Station", 12.9770, 77.5710),
    ("Majestic", 12.9775, 77.5715),
    ("Vidhana Soudha", 12.9800, 77.5920),
    ("Cubbon Park", 12.9810, 77.5970),
    ("MG Road", 12.9757, 77.6060),
    ("Trinity", 12.9730, 77.6170),
    ("Indiranagar", 12.9780, 77.6380),
    ("Baiyappanahalli", 12.9900, 77.6420),
    ("KR Pura", 12.9920, 77.6700),
    ("Hoodi", 12.9920, 77.7150),
    ("Whitefield (Kadugodi)", 12.9960, 77.7600),
]

GREEN_LINE = [
    ("Nagasandra", 13.0490, 77.5010),
    ("Yeshwanthpur", 13.0240, 77.5540),
    ("Rajajinagar", 12.9960, 77.5550),
    ("Majestic", 12.9775, 77.5715),
    ("KR Market", 12.9610, 77.5760),
    ("Lalbagh", 12.9520, 77.5850),
    ("Jayanagar", 12.9400, 77.5830),
    ("Banashankari", 12.9250, 77.5460),
    ("Yelachenahalli", 12.9000, 77.5700),
    ("Silk Institute", 12.8870, 77.5230),
]

DISTRICT_HQS = {
    "Bengaluru", "Mysuru", "Mangaluru", "Hubballi", "Dharwad", "Belagavi",
    "Shivamogga", "Tumakuru", "Mandya", "Hassan", "Davanagere", "Udupi",
    "Ballari", "Kalaburagi", "Vijayapura", "Chikkamagaluru", "Madikeri",
    "Kolar", "Chitradurga", "Raichur", "Bidar", "Bagalkot", "Karwar",
    "Gadag", "Haveri", "Koppal", "Chamarajanagar", "Yadgir",
}

# Corridor bus routes (KSRTC-style, DEMO). Each item is a list of stop names.
BUS_CORRIDORS = [
    ["Bengaluru", "Ramanagara", "Channapatna", "Maddur", "Mandya", "Srirangapatna", "Mysuru"],
    ["Bengaluru", "Nelamangala", "Tumakuru", "Sira", "Chitradurga", "Davanagere", "Ranebennur", "Haveri", "Hubballi"],
    ["Hubballi", "Dharwad", "Belagavi"],
    ["Bengaluru", "Channarayapatna", "Hassan", "Sakleshpur", "Puttur", "Mangaluru"],
    ["Mysuru", "Hunsur", "Kushalnagar", "Madikeri"],
    ["Mysuru", "Holenarasipura", "Hassan"],
    ["Bengaluru", "Hoskote", "Kolar"],
    ["Bengaluru", "Devanahalli", "Chikkaballapur", "Bagepalli"],
    ["Bengaluru", "Yelahanka", "Doddaballapur"],
    ["Bengaluru", "Ramanagara", "Kanakapura"],
    ["Tumakuru", "Gubbi", "Tiptur", "Channarayapatna"],
    ["Tumakuru", "Sira", "Chitradurga", "Hosapete", "Ballari"],
    ["Belagavi", "Saundatti", "Ramdurg", "Bagalkot", "Vijayapura"],
    ["Vijayapura", "Kalaburagi"],
    ["Kalaburagi", "Chittapur", "Yadgir", "Raichur"],
    ["Raichur", "Sindhanur", "Hosapete", "Koppal", "Hubballi"],
    ["Hubballi", "Gadag", "Koppal", "Hosapete", "Ballari"],
    ["Hubballi", "Gadag", "Kushtagi", "Raichur"],
    ["Shivamogga", "Bhadravati", "Tarikere", "Kadur", "Chikkamagaluru"],
    ["Shivamogga", "Sagara", "Honnavar"],
    ["Chikkamagaluru", "Mudigere", "Belthangady", "Mangaluru"],
    ["Mangaluru", "Udupi", "Kundapura", "Bhatkal", "Honnavar", "Kumta", "Ankola", "Karwar"],
    ["Mysuru", "Nanjangud", "Chamarajanagar"],
    ["Mysuru", "T Narasipura", "Kollegal"],
    ["Hassan", "Belur", "Chikkamagaluru"],
    ["Belagavi", "Gokak", "Jamkhandi", "Mudhol", "Bagalkot"],
    ["Kalaburagi", "Basavakalyan", "Bidar"],
    ["Bidar", "Humnabad", "Kalaburagi"],
    ["Davanagere", "Harihar", "Shivamogga"],
    ["Dharwad", "Kalghatgi", "Yellapur", "Sirsi", "Honnavar"],
    ["Bengaluru", "Chikkaballapur", "Chintamani", "Kolar"],
]


# Native-script aliases so voice/text search works in regional languages.
NATIVE_ALIASES = {
    "Bengaluru": ["ಬೆಂಗಳೂರು", "बेंगलुरु", "बेंगलूरु", "பெங்களூரு", "బెంగళూరు", "ബെംഗളൂരു", "बंगळुरू", "বেঙ্গালুরু", "بنگلورو", "બેંગલુરુ", "ਬੰਗਲੌਰ", "ବେଙ୍ଗାଲୁରୁ", "বেংগালুৰু"],
    "Mysuru": ["ಮೈಸೂರು", "मैसूरु", "मैसूर", "மைசூரு", "మైసూరు", "മൈസൂരു", "म्हैसूर", "মহীশূর", "میسور", "મૈસૂર", "ਮੈਸੂਰ", "ମହୀଶୂର", "মহীশূৰ"],
    "Mangaluru": ["ಮಂಗಳೂರು", "मंगलुरु", "मंगळूरु", "மங்களூரு", "మంగళూరు", "മംഗളൂരു", "मंगळूर", "মঙ্গলুরু", "منگلورو", "મંગળુરુ", "ਮੰਗਲੌਰ", "ମଙ୍ଗାଲୁରୁ", "মংগলুৰু"],
    "Hubballi": ["ಹುಬ್ಬಳ್ಳಿ", "हुब्बल्लि", "हुबळी", "ஹుబ್ಬಳ್ಳಿ", "హుబ్బళ్ళి", "ഹുബ്ബള്ളി", "হুব্বলি", "ہبلی", "હુબ્બલ્લી", "ਹੁਬਲੀ", "ହୁବ୍ବଳ୍ଳି", "হুব্বলী"],
    "Belagavi": ["ಬೆಳಗಾವಿ", "बेलगावी", "बेळगाव", "பெலகாவி", "బెళగావి", "ബെലഗാവി", "বেলাগাভি", "بیلگاوی", "બેલગાવી", "ਬੇਲਗਾਵੀ", "ବେଲଗାଭି", "বেলগাৱি"],
    "Dharwad": ["ಧಾರವಾಡ", "धारवाड़", "धारवाड", "தார்வாட்", "ధార్వాడ", "ധാർവാഡ്", "ধারওয়াড়", "دھارواڑ", "ધારવાડ", "ਧਾਰਵਾੜ", "ଧାରୱାଡ", "ধাৰৱাড"],
    "Shivamogga": ["ಶಿವಮೊಗ್ಗ", "शिवमोग्गा", "शिवमोगा", "சிவமோகா", "శివమొగ్గ", "ശിവമോഗ്ഗ", "শিবমোগা", "شیوموگا", "શિવમોગ્ગા", "ਸ਼ਿਵਮੋਗਾ", "ଶିବମୋଗ୍ଗା", "শিৱমগ্গা"],
    "Tumakuru": ["ತುಮಕೂರು", "तुमकुरु", "तुमकूरु", "தும்கூர்", "తుమకూరు", "തുമക്കൂരു", "তুমকুরু", "تمکور", "તુમકુરુ", "ਤੁਮਕੁਰੂ", "ତୁମକୁରୁ", "তুমকুৰু"],
    "Udupi": ["ಉಡುಪಿ", "उडुपी", "உடுப்பி", "ఉడుపి", "ഉഡുപ്പി", "উদুপি", "ادوپی", "ઉડુપી", "ਉਡੁਪੀ", "ଉଡୁପି", "উদুপী"],
    "Kalaburagi": ["ಕಲಬುರಗಿ", "कलबुर्गी", "கலபுர்கி", "కలబురగి", "കലബുറഗി", "কলবুর্গি", "کلبرگی", "કલબુર્ગી", "ਕਲਬੁਰਗੀ", "କଲବୁରଗି", "কলবুৰ্গী"],
    "Kolar": ["ಕೋಲಾರ", "कोलार", "கோலார்", "కోలారు", "കോലാർ", "কোলার", "کولار", "કોલાર", "ਕੋਲਾਰ", "କୋଲାର", "কোলাৰ"],
    "Hassan": ["ಹಾಸನ", "हासन", "ஹாசன்", "హాసన్", "ഹാസൻ", "হাসান", "ہاسن", "હાસન", "ਹਾਸਨ", "ହାସନ", "হাছান"],
    "Mandya": ["ಮಂಡ್ಯ", "मंड्या", "மண்டியா", "మండ్యా", "മണ്ഡ്യ", "মন্ড্যা", "منڈیا", "મંડ્યા", "ਮੰਡਿਆ", "ମଣ୍ଡ୍ୟା", "মণ্ড্যা"],
    "Davanagere": ["ದಾವಣಗೆರೆ", "दावणगेरे", "தாவணகெரே", "దావణగెరె", "ദാവണഗെരെ", "দাবণগেরে", "داونگیرے", "દાવણગેરે", "ਦਾਵਣਗੇਰੇ", "ଦାବଣଗେରେ", "দাৱণগেৰে"],
    "Ballari": ["ಬಳ್ಳಾರಿ", "बल्लारी", "பெல்லாரி", "బళ్లారి", "ബെല്ലാരി", "বেল্লারি", "بلاری", "બલ્લારી", "ਬੱਲਾਰੀ", "ବଲ୍ଲାରୀ", "বল্লাৰী"],
    "Vijayapura": ["ವಿಜಯಪುರ", "विजयपुरा", "விஜயபுரா", "విజయపుర", "വിജയപുര", "বিজয়পুর", "وجے پورہ", "વિજયપુરા", "ਵਿਜੇਪੁਰਾ", "ବିଜୟପୁର", "বিজয়পুৰ"],
    "Chikkamagaluru": ["ಚಿಕ್ಕಮಗಳೂರು", "चिक्कमगलूरु", "சிக்கமகளூரு", "చిక్కమగళూరు", "ചിക്കമഗളൂരു", "চিকমগালুর", "چکمگلور", "ચિક્કમગલૂરુ", "ਚਿੱਕਮਗਲੂਰੂ", "ଚିକ୍କମଗଲୂରୁ", "চিক্কমগলুৰু"],
    "Raichur": ["ರಾಯಚೂರು", "रायचूर", "ராய்ச்சூர்", "రాయచూరు", "റായ്ച്ചൂർ", "রায়চুর", "رائچور", "રાયચૂર", "ਰਾਏਚੂਰ", "ରାୟଚୁର", "ৰায়চুৰ"],
    "Chitradurga": ["ಚಿತ್ರದುರ್ಗ", "चित्रदुर्ग", "சித்ரதுர்கா", "చిత్రదుర్గ", "ചിത്രദുർഗ", "চিত্রদুর্গ", "چتردرگ", "ચિત્રદુર્ગ", "ਚਿਤ੍ਰਦੁਰਗ", "ଚିତ୍ରଦୁର୍ଗ", "চিত্ৰদুৰ্গ"],
    "Bidar": ["ಬೀದರ್", "बीदर", "பீதர்", "బీదర్", "ബീദർ", "বিদার", "بیدر", "બીદર", "ਬੀਦਰ", "ବିଦର", "বীদৰ"],
    "Bagalkot": ["ಬಾಗಲಕೋಟೆ", "बागलकोट", "பாகல்கோட்", "బాగలకోట", "ബാഗൽകോട്ട്", "বাগলকোট", "باگلکوٹ", "બાગલકોટ", "ਬਾਗਲਕੋਟ", "ବାଗଲକୋଟ", "বাগলকোট"],
    "Gadag": ["ಗದಗ", "गदग", "கதக்", "గదగ్", "ഗദഗ്", "গদগ", "گدگ", "ગદગ", "ਗਦਗ", "ଗଦଗ", "গদগ"],
    "Haveri": ["ಹಾವೇರಿ", "हावेरी", "ஹாவேரி", "హావేరి", "ഹാവേരി", "হাবেরী", "ہاویری", "હાવેરી", "ਹਾਵੇੜੀ", "ହାବେରୀ", "হাৱেৰী"],
    "Karwar": ["ಕಾರವಾರ", "कारवार", "கார்வார்", "కార్వార్", "കാർവാർ", "কারওয়ার", "کاروار", "કારવાર", "ਕਾਰਵਾਰ", "କାରୱାର", "কাৰৱাৰ"],
    "Mysuru Palace": ["ಮೈಸೂರು ಅರಮನೆ", "मैसूर पैलेस", "மைசூரு அரண்மனை", "மைசூர் அரண்மனை", "మైసూరు ప్యాలెస్", "మైసూర్ ప్యాలెస్", "മൈസൂരു കൊട്ടാരം", "মাইসোর প্রাসাদ", "میسور محل", "મૈસૂર પેલેસ", "ਮੈਸੂਰ ਪੈਲੇਸ", "ମହୀଶୂର ପ୍ରାସାଦ"],
    "Majestic (Kempegowda Bus Station)": ["ಮೆಜೆಸ್ಟಿಕ್", "मेजेस्टिक", "மெஜஸ்டிக்", "మెజెస్టిక్", "മെജസ്റ്റിക്", "মেজেস্টিক", "میجسٹک", "મેજેસ્ટિક", "ਮੈਜੇਸਟਿਕ", "ମେଜେଷ୍ଟିକ", "মেজেষ্টিক"],
    "Kempegowda International Airport": ["ವಿಮಾನ ನಿಲ್ದಾಣ", "ಕೆಂಪೇಗೌಡ ಅಂತರರಾಷ್ಟ್ರೀಯ ವಿಮಾನ ನಿಲ್ದಾಣ", "हवाई अड्डा", "विमानतळ", "விமான நிலையம்", "విమానాశ్రయం", "വിമാനത്താവളം", "বিমানবন্দর", "ہوائی اڈہ", "એરપોર્ટ", "ਏਅਰਪੋਰਟ", "ବିମାନବନ୍ଦର", "বিমানবন্দৰ"],
    "Chamundi Hills": ["ಚಾಮುಂಡಿ ಬೆಟ್ಟ", "चामुंडी पहाड़ी", "சாமுண்டி மலை", "చాముండి కొండ", "ചാമുണ്ഡി ഹിൽസ്", "চামুন্ডি পাহাড়"],
    "Whitefield": ["ವೈಟ್‌ಫೀಲ್ಡ್", "व्हाइटफील्ड", "வைட்ஃபீல்டு", "వైట్‌ఫీల్డ్", "വൈറ്റ്ഫീൽഡ്", "হোয়াইটফিল্ড"],
    "Electronic City": ["ಎಲೆಕ್ಟ್ರಾನಿಕ್ ಸಿಟಿ", "इलेक्ट्रॉनिक सिटी", "எலக்ட்ரானிக் சிட்டி", "ఎలక్ట్రానిక్ సిటీ", "ഇലക്ട്രോണിക് സിറ്റി", "ইলেকট্রনিক সিটি"],
}


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def route_mode_params(mode: str):
    if mode == "metro":
        return 32.0, 1.0, 4.0
    if mode == "train":
        return 55.0, 2.0, 15.0
    if mode == "city_bus":
        return 20.0, 1.0, 6.0
    return 42.0, 1.0, 8.0  # intercity bus


def build_dataset():
    """Return {'stops': [...], 'routes': [...]} for seeding the database."""
    now = datetime.now(timezone.utc)
    stops = {}
    town_coords = {}

    def add_stop(sid, name, city, district, lat, lon, accessibility, facilities, aliases=None):
        stops[sid] = {
            "id": sid, "name": name, "city": city, "district": district,
            "lat": lat, "lon": lon, "accessibility": accessibility,
            "facilities": facilities or [], "aliases": aliases or [],
            "source_type": DEMO_SOURCE, "updated_at": now,
        }

    for name, district, lat, lon in TOWNS:
        town_coords[name] = (lat, lon)
        acc = "verified_accessible" if name in DISTRICT_HQS else "unknown"
        add_stop(town_id(name), name, name, district, lat, lon, acc,
                 ["ramp"] if acc == "verified_accessible" else [],
                 ALIASES.get(name, []) + NATIVE_ALIASES.get(name, []))

    for (name, city, district, lat, lon, acc, fac, aliases) in LANDMARKS:
        add_stop(lm_id(name), name, city, district, lat, lon, acc, fac,
                 list(aliases) + NATIVE_ALIASES.get(name, []))

    for name, lat, lon in PURPLE_LINE + GREEN_LINE:
        sid = metro_id(name)
        if sid in stops:
            continue
        fac = ["lift", "ramp", "tactile_paving"]
        if name in {"Majestic", "MG Road", "City Railway Station"}:
            fac.append("accessible_toilet")
        add_stop(sid, name + " Metro Station", "Bengaluru", "Bengaluru Urban",
                 lat, lon, "verified_accessible", fac, [name + " metro"])

    routes = []

    def add_route(rid, name, operator, mode, stop_ids, source_type=DEMO_SOURCE):
        stop_ids = [s for s in stop_ids if s in stops]
        if len(stop_ids) < 2:
            return
        speed, dwell, wait = route_mode_params(mode)
        routes.append({
            "id": rid, "name": name, "operator": operator, "mode": mode,
            "stop_ids": stop_ids, "speed_kmh": speed, "dwell_min": dwell,
            "board_wait_min": wait, "source_type": source_type, "updated_at": now,
        })

    # Intercity KSRTC-style bus corridors
    for i, corridor in enumerate(BUS_CORRIDORS):
        ids = [town_id(x) for x in corridor]
        add_route(f"bus-corridor-{i+1}", "KSRTC Bus: " + " – ".join(corridor),
                  "KSRTC (demo sample)", "bus", ids)

    # Auto-generated district bus links between nearby towns (keeps network connected)
    names = [t[0] for t in TOWNS]
    pairs = set()
    for corridor in BUS_CORRIDORS:
        for a, b in zip(corridor, corridor[1:]):
            pairs.add(tuple(sorted((a, b))))
    links = []
    for a in names:
        la, lo = town_coords[a]
        near = []
        for b in names:
            if a == b:
                continue
            lb, lob = town_coords[b]
            d = haversine_km(la, lo, lb, lob)
            if 12 <= d <= 85:
                near.append((d, b))
        near.sort()
        for d, b in near[:3]:
            key = tuple(sorted((a, b)))
            if key not in pairs:
                pairs.add(key)
                links.append(key)
    for i, (a, b) in enumerate(links):
        add_route(f"district-bus-{i+1}", f"District Bus: {a} – {b}",
                  "KSRTC District Bus (demo sample)", "bus",
                  [town_id(a), town_id(b)])

    # City bus routes (use landmark / metro stop ids where sensible)
    city_bus_routes = [
        ("BMTC Route 1: Majestic – KR Market – Shivajinagar – MG Road – Indiranagar – Whitefield",
         [lm_id("Majestic (Kempegowda Bus Station)"), lm_id("KR Market"), lm_id("Shivajinagar"),
          lm_id("MG Road"), lm_id("Indiranagar"), lm_id("Whitefield")]),
        ("BMTC Route 2: Majestic – Rajajinagar – Yeshwanthpur – Hebbal – Airport",
         [lm_id("Majestic (Kempegowda Bus Station)"), lm_id("Rajajinagar"), lm_id("Yeshwanthpur"),
          lm_id("Hebbal"), lm_id("Kempegowda International Airport")]),
        ("BMTC Route 3: Majestic – Cubbon Park – Lalbagh – Jayanagar – Banashankari",
         [lm_id("Majestic (Kempegowda Bus Station)"), lm_id("Cubbon Park"), lm_id("Lalbagh"),
          lm_id("Jayanagar"), lm_id("Banashankari")]),
        ("BMTC Route 4: Majestic – Madiwala – Electronic City",
         [lm_id("Majestic (Kempegowda Bus Station)"), lm_id("Madiwala"), lm_id("Electronic City")]),
        ("BMTC Route 5: Shivajinagar – MG Road – Indiranagar",
         [lm_id("Shivajinagar"), lm_id("MG Road"), lm_id("Indiranagar")]),
        ("Mysuru City Bus 1: City Bus Stand – Palace – Zoo – Chamundi Hills",
         [lm_id("Mysuru City Bus Stand"), lm_id("Mysuru Palace"), lm_id("Mysuru Zoo"), lm_id("Chamundi Hills")]),
        ("Mysuru City Bus 2: City Bus Stand – City Railway Station – Palace",
         [lm_id("Mysuru City Bus Stand"), lm_id("Mysuru City Railway Station"), lm_id("Mysuru Palace")]),
        ("Mangaluru City Bus 1: Central Station – Hampankatta – Kadri – KSRTC Bus Stand – Panambur Beach",
         [lm_id("Mangaluru Central Railway Station"), lm_id("Mangaluru Hampankatta"), lm_id("Mangaluru Kadri"),
          lm_id("Mangaluru KSRTC Bus Stand (Bejai)"), lm_id("Panambur Beach")]),
        ("Hubballi-Dharwad City Bus 1: Hubballi Railway Station – Hubballi Old Bus Stand – Dharwad CBT",
         [lm_id("Hubballi Railway Station"), lm_id("Hubballi Old Bus Stand"), lm_id("Dharwad CBT")]),
        ("Udupi City Bus 1: Udupi Bus Stand – Udupi Railway Station – Manipal",
         [lm_id("Udupi Bus Stand"), lm_id("Udupi Railway Station"), town_id("Manipal")]),
        ("Udupi City Bus 2: Udupi Bus Stand – Malpe Beach",
         [lm_id("Udupi Bus Stand"), lm_id("Malpe Beach")]),
        ("Belagavi City Bus 1: Belagavi Railway Station – Belagavi CBT",
         [lm_id("Belagavi Railway Station"), lm_id("Belagavi CBT")]),
    ]
    for i, (name, ids) in enumerate(city_bus_routes):
        add_route(f"city-bus-{i+1}", name, "City Bus (demo sample)", "city_bus", ids)

    # Metro (Namma Metro-style demo, only Bengaluru has verified data in this demo)
    add_route("metro-purple", "Namma Metro Purple Line (demo): Challaghatta – Whitefield",
              "Bengaluru Metro (demo sample)", "metro", [metro_id(n) for n, _, _ in PURPLE_LINE])
    add_route("metro-green", "Namma Metro Green Line (demo): Nagasandra – Silk Institute",
              "Bengaluru Metro (demo sample)", "metro", [metro_id(n) for n, _, _ in GREEN_LINE])

    # Demo train routes
    train_routes = [
        ("Train (demo): Bengaluru – Mysuru Express",
         ["Bengaluru", "Ramanagara", "Channapatna", "Maddur", "Mandya", "Srirangapatna", "Mysuru"]),
        ("Train (demo): Bengaluru – Hubballi Janashatabdi",
         ["Bengaluru", "Tumakuru", "Tiptur", "Davanagere", "Haveri", "Hubballi"]),
        ("Train (demo): Bengaluru – Mangaluru Express",
         ["Bengaluru", "Hassan", "Sakleshpur", "Puttur", "Mangaluru"]),
        ("Train (demo): Hubballi – Belagavi Passenger",
         ["Hubballi", "Dharwad", "Belagavi"]),
    ]
    for i, (name, places) in enumerate(train_routes):
        add_route(f"train-{i+1}", name, "Indian Railways (demo sample)", "train",
                  [town_id(p) for p in places])

    return {"stops": list(stops.values()), "routes": routes}


# Small phrase book for the assistant's reply line (best-effort translations).
ASSISTANT_PHRASES = {
    "en": {
        "found": "I found {n} route option(s) from {src} to {dst}. They come from the demo transport dataset.",
        "none": "I could not find a route from {src} to {dst} with your current preferences. {reason}",
        "ask_dest": "Where do you want to go? You can type a place in Karnataka, for example Mysuru.",
        "ask_src": "Where are you starting from? You can type a place in Karnataka, for example Bengaluru.",
        "explain": "Here is the journey from {src} to {dst}: {summary}",
        "delay": "I cannot verify live delays because no live feed is connected. The delay shown on routes is a rule-based demo estimate.",
        "help": "I can plan a journey between places in Karnataka and explain route options. Try: Find a route from Bengaluru to Mysuru with minimum walking.",
        "greet": "Hello! I am the TRANSITIQ travel assistant. Tell me where you want to go, for example: From Bengaluru to Mysuru.",
    },
    "kn": {
        "found": "{src} ಇಂದ {dst} ಗೆ {n} ಮಾರ್ಗ ಆಯ್ಕೆ ಸಿಕ್ಕಿವೆ. ಇವು ಡೆಮೊ ಸಾರಿಗೆ ದತ್ತಾಂಶದಿಂದ ಬಂದಿವೆ.",
        "none": "{src} ಇಂದ {dst} ಗೆ ನಿಮ್ಮ ಆಯ್ಕೆಗಳಿಗೆ ಮಾರ್ಗ ಸಿಗಲಿಲ್ಲ. {reason}",
        "ask_dest": "ನೀವು ಎಲ್ಲಿಗೆ ಹೋಗಬೇಕು? ಕರ್ನಾಟಕದ ಸ್ಥಳವನ್ನು ಟೈಪ್ ಮಾಡಿ, ಉದಾಹರಣೆಗೆ ಮೈಸೂರು.",
        "ask_src": "ನೀವು ಎಲ್ಲಿಂದ ಹೊರಡುತ್ತೀರಿ? ಕರ್ನಾಟಕದ ಸ್ಥಳವನ್ನು ಟೈಪ್ ಮಾಡಿ, ಉದಾಹರಣೆಗೆ ಬೆಂಗಳೂರು.",
        "explain": "{src} ಇಂದ {dst} ಗೆ ಪ್ರಯಾಣ: {summary}",
        "delay": "ನೇರ ವಾಹನ ಮಾಹಿತಿ ಸಂಪರ್ಕ ಇಲ್ಲದ ಕಾರಣ ವಿಳಂಬವನ್ನು ಖಚಿತಪಡಿಸಲು ಆಗುವುದಿಲ್ಲ. ತೋರಿಸುವ ವಿಳಂಬ ಡೆಮೊ ಅಂದಾಜು.",
        "help": "ಕರ್ನಾಟಕದ ಸ್ಥಳಗಳ ನಡುವೆ ಮಾರ್ಗ ಯೋಜಿಸಬಲ್ಲೆ. ಉದಾಹರಣೆ: ಬೆಂಗಳೂರಿನಿಂದ ಮೈಸೂರಿಗೆ ಕಡಿಮೆ ನಡಿಗೆಯ ಮಾರ್ಗ ತೋರಿಸಿ.",
        "greet": "ನಮಸ್ಕಾರ! ನಾನು TRANSITIQ ಪ್ರಯಾಣ ಸಹಾಯಕ. ನೀವು ಎಲ್ಲಿಗೆ ಹೋಗಬೇಕು ಎಂದು ಹೇಳಿ.",
    },
    "hi": {
        "found": "{src} से {dst} तक {n} मार्ग विकल्प मिले। ये डेमो परिवहन डेटा से हैं।",
        "none": "{src} से {dst} तक आपकी वर्तमान पसंद के अनुसार कोई मार्ग नहीं मिला। {reason}",
        "ask_dest": "आप कहाँ जाना चाहते हैं? कर्नाटक का कोई स्थान लिखें, जैसे मैसूरु।",
        "ask_src": "आप कहाँ से शुरू कर रहे हैं? कर्नाटक का कोई स्थान लिखें, जैसे बेंगलुरु।",
        "explain": "{src} से {dst} तक की यात्रा: {summary}",
        "delay": "लाइव डेटा फीड जुड़ा नहीं है, इसलिए मैं देरी की पुष्टि नहीं कर सकता। दिखाई गई देरी नियम-आधारित डेमो अनुमान है।",
        "help": "मैं कर्नाटक के स्थानों के बीच मार्ग बता सकता हूँ। उदाहरण: बेंगलुरु से मैसूरु कम चलने वाला मार्ग बताइए।",
        "greet": "नमस्ते! मैं TRANSITIQ यात्रा सहायक हूँ। बताइए आप कहाँ जाना चाहते हैं।",
    },
    "ta": {
        "found": "{src} முதல் {dst} வரை {n} வழி விருப்பங்கள் கிடைத்தன. இவை டெமோ போக்குவரத்து தரவிலிருந்து வருகின்றன.",
        "none": "{src} முதல் {dst} வரை உங்கள் விருப்பங்களுக்கு ஏற்ற வழி கிடைக்கவில்லை. {reason}",
        "ask_dest": "நீங்கள் எங்கு செல்ல விரும்புகிறீர்கள்? கர்நாடகாவின் ஓர் இடத்தை உள்ளிடவும், எடுத்துக்காட்டாக மைசூரு.",
        "ask_src": "நீங்கள் எங்கிருந்து புறப்படுகிறீர்கள்? கர்நாடகாவின் ஓர் இடத்தை உள்ளிடவும், எடுத்துக்காட்டாக பெங்களூரு.",
        "explain": "{src} முதல் {dst} வரையிலான பயணம்: {summary}",
        "delay": "நேரடி தரவு இணைப்பு இல்லாததால் தாமதத்தை உறுதிப்படுத்த முடியாது. காட்டப்படும் தாமதம் விதி அடிப்படையிலான டெமோ மதிப்பீடு.",
        "help": "கர்நாடகாவின் இடங்களுக்கு இடையே வழியை திட்டமிட முடியும். எடுத்துக்காட்டு: பெங்களூரு முதல் மைசூரு வரை குறைந்த நடைப்பயண வழி.",
        "greet": "வணக்கம்! நான் TRANSITIQ பயண உதவியாளர். எங்கு செல்ல விரும்புகிறீர்கள் என்று சொல்லுங்கள்.",
    },
    "te": {
        "found": "{src} నుండి {dst} వరకు {n} మార్గ ఎంపికలు దొరికాయి. ఇవి డెమో రవాణా డేటా నుండి వచ్చాయి.",
        "none": "{src} నుండి {dst} వరకు మీ ప్రస్తుత ఎంపికలకు మార్గం దొరకలేదు. {reason}",
        "ask_dest": "మీరు ఎక్కడికి వెళ్లాలనుకుంటున్నారు? కర్ణాటకలోని ప్రదేశాన్ని టైప్ చేయండి, ఉదాహరణకు మైసూరు.",
        "ask_src": "మీరు ఎక్కడి నుండి బయలుదేరుతున్నారు? కర్ణాటకలోని ప్రదేశాన్ని టైప్ చేయండి, ఉదాహరణకు బెంగళూరు.",
        "explain": "{src} నుండి {dst} వరకు ప్రయాణం: {summary}",
        "delay": "లైవ్ డేటా ఫీడ్ లేనందున ఆలస్యాన్ని నిర్ధారించలేను. చూపించే ఆలస్యం నియమ ఆధారిత డెమో అంచనా.",
        "help": "కర్ణాటక ప్రదేశాల మధ్య మార్గాలను ప్లాన్ చేయగలను. ఉదాహరణ: బెంగళూరు నుండి మైసూరు తక్కువ నడక మార్గం.",
        "greet": "నమస్కారం! నేను TRANSITIQ ప్రయాణ సహాయకుడిని. మీరు ఎక్కడికి వెళ్లాలనుకుంటున్నారు?",
    },
    "ml": {
        "found": "{src} മുതൽ {dst} വരെ {n} റൂട്ട് ഓപ്ഷനുകൾ കണ്ടെത്തി. ഇവ ഡെമോ ഗതാഗത ഡാറ്റയിൽ നിന്നുള്ളവയാണ്.",
        "none": "{src} മുതൽ {dst} വരെ നിങ്ങളുടെ ഇപ്പോഴത്തെ മുൻഗണനകൾക്ക് അനുയോജ്യമായ റൂട്ട് കണ്ടെത്തിയില്ല. {reason}",
        "ask_dest": "നിങ്ങൾക്ക് എങ്ങോട്ട് പോകണം? കർണാടകയിലെ ഒരു സ്ഥലം ടൈപ്പ് ചെയ്യുക, ഉദാഹരണത്തിന് മൈസൂരു.",
        "ask_src": "നിങ്ങൾ എവിടെ നിന്ന് പുറപ്പെടുന്നു? കർണാടകയിലെ ഒരു സ്ഥലം ടൈപ്പ് ചെയ്യുക, ഉദാഹരണത്തിന് ബെംഗളൂരു.",
        "explain": "{src} മുതൽ {dst} വരെയുള്ള യാത്ര: {summary}",
        "delay": "ലൈവ് ഡാറ്റ ഫീഡ് ഇല്ലാത്തതിനാൽ കാലതാമസം സ്ഥിരീകരിക്കാനാവില്ല. കാണിക്കുന്ന കാലതാമസം നിയമാധിഷ്ഠിത ഡെമോ കണക്കാണ്.",
        "help": "കർണാടകയിലെ സ്ഥലങ്ങൾക്കിടയിൽ റൂട്ട് പ്ലാൻ ചെയ്യാൻ കഴിയും. ഉദാഹരണം: ബെംഗളൂരുവിൽ നിന്ന് മൈസൂരുവിലേക്ക് കുറഞ്ഞ നടത്തമുള്ള റൂട്ട്.",
        "greet": "നമസ്കാരം! ഞാൻ TRANSITIQ യാത്രാ സഹായിയാണ്. നിങ്ങൾക്ക് എങ്ങോട്ട് പോകണം?",
    },
    "mr": {
        "found": "{src} ते {dst} पर्यंत {n} मार्ग पर्याय सापडले. हे डेमो वाहतूक डेटावर आधारित आहेत.",
        "none": "{src} ते {dst} पर्यंत तुमच्या सध्याच्या पसंतीनुसार मार्ग सापडला नाही. {reason}",
        "ask_dest": "तुम्हाला कुठे जायचे आहे? कर्नाटकमधील ठिकाणाचे नाव लिहा, उदा. म्हैसूर.",
        "ask_src": "तुम्ही कुठून सुरुवात करत आहात? कर्नाटकमधील ठिकाणाचे नाव लिहा, उदा. बेंगळुरू.",
        "explain": "{src} ते {dst} पर्यंतचा प्रवास: {summary}",
        "delay": "थेट डेटा फीड जोडलेला नाही, त्यामुळे विलंब निश्चित करता येत नाही. दाखवलेला विलंब नियम-आधारित डेमो अंदाज आहे.",
        "help": "मी कर्नाटकमधील ठिकाणांदरम्यान मार्ग सुचवू शकतो. उदा. बेंगळुरू ते म्हैसूर कमी चालण्याचा मार्ग.",
        "greet": "नमस्कार! मी TRANSITIQ प्रवास सहाय्यक आहे. तुम्हाला कुठे जायचे आहे?",
    },
    "bn": {
        "found": "{src} থেকে {dst} পর্যন্ত {n}টি রুটের বিকল্প পাওয়া গেছে। এগুলি ডেমো পরিবহন ডেটা থেকে নেওয়া।",
        "none": "{src} থেকে {dst} পর্যন্ত আপনার বর্তমান পছন্দ অনুযায়ী কোনো রুট পাওয়া যায়নি। {reason}",
        "ask_dest": "আপনি কোথায় যেতে চান? কর্ণাটকের একটি স্থানের নাম লিখুন, যেমন মহীশূর।",
        "ask_src": "আপনি কোথা থেকে যাত্রা শুরু করছেন? কর্ণাটকের একটি স্থানের নাম লিখুন, যেমন বেঙ্গালুরু।",
        "explain": "{src} থেকে {dst} পর্যন্ত যাত্রা: {summary}",
        "delay": "লাইভ ডেটা ফিড সংযুক্ত নেই, তাই বিলম্ব নিশ্চিত করা যায় না। দেখানো বিলম্ব নিয়মভিত্তিক ডেমো অনুমান।",
        "help": "আমি কর্ণাটকের স্থানগুলির মধ্যে রুট পরিকল্পনা করতে পারি। যেমন: বেঙ্গালুরু থেকে মহীশূর কম হাঁটার রুট।",
        "greet": "নমস্কার! আমি TRANSITIQ ভ্রমণ সহায়ক। আপনি কোথায় যেতে চান?",
    },
    "ur": {
        "found": "{src} سے {dst} تک {n} راستے کے اختیارات ملے۔ یہ ڈیمو ٹرانسپورٹ ڈیٹا سے ہیں۔",
        "none": "{src} سے {dst} تک آپ کی موجودہ ترجیحات کے مطابق کوئی راستہ نہیں ملا۔ {reason}",
        "ask_dest": "آپ کہاں جانا چاہتے ہیں؟ کرناٹک کی جگہ کا نام لکھیں، مثلاً میسور۔",
        "ask_src": "آپ کہاں سے سفر شروع کر رہے ہیں؟ کرناٹک کی جگہ کا نام لکھیں، مثلاً بنگلورو۔",
        "explain": "{src} سے {dst} تک کا سفر: {summary}",
        "delay": "لائیو ڈیٹا فیڈ منسلک نہیں ہے، اس لیے تاخیر کی تصدیق نہیں کر سکتا۔ دکھائی گئی تاخیر قاعدے پر مبنی ڈیمو اندازہ ہے۔",
        "help": "میں کرناٹک کی جگہوں کے درمیان راستہ بتا سکتا ہوں۔ مثلاً: بنگلورو سے میسور کم چلنے والا راستہ۔",
        "greet": "ہیلو! میں TRANSITIQ سفری معاون ہوں۔ بتائیں آپ کہاں جانا چاہتے ہیں۔",
    },
    "gu": {
        "found": "{src} થી {dst} સુધી {n} માર્ગ વિકલ્પો મળ્યા. આ ડેમો પરિવહન ડેટામાંથી છે.",
        "none": "{src} થી {dst} સુધી તમારી વર્તમાન પસંદગી મુજબ કોઈ માર્ગ મળ્યો નથી. {reason}",
        "ask_dest": "તમે ક્યાં જવા માગો છો? કર્ણાટકનું સ્થળ લખો, જેમ કે મૈસૂર.",
        "ask_src": "તમે ક્યાંથી શરૂ કરી રહ્યા છો? કર્ણાટકનું સ્થળ લખો, જેમ કે બેંગલુરુ.",
        "explain": "{src} થી {dst} સુધીની મુસાફરી: {summary}",
        "delay": "લાઇવ ડેટા ફીડ જોડાયેલ નથી, તેથી વિલંબની પુષ્ટિ કરી શકતો નથી. દેખાતો વિલંબ નિયમ-આધારિત ડેમો અંદાજ છે.",
        "help": "હું કર્ણાટકના સ્થળો વચ્ચે માર્ગ આયોજન કરી શકું છું. ઉદાહરણ: બેંગલુરુથી મૈસૂર ઓછું ચાલવાનો માર્ગ.",
        "greet": "નમસ્તે! હું TRANSITIQ મુસાફરી સહાયક છું. તમે ક્યાં જવા માગો છો?",
    },
    "pa": {
        "found": "{src} ਤੋਂ {dst} ਤੱਕ {n} ਰਸਤੇ ਦੇ ਵਿਕਲਪ ਮਿਲੇ। ਇਹ ਡੈਮੋ ਟਰਾਂਸਪੋਰਟ ਡੇਟਾ ਤੋਂ ਹਨ।",
        "none": "{src} ਤੋਂ {dst} ਤੱਕ ਤੁਹਾਡੀ ਮੌਜੂਦਾ ਪਸੰਦ ਮੁਤਾਬਕ ਕੋਈ ਰਸਤਾ ਨਹੀਂ ਮਿਲਿਆ। {reason}",
        "ask_dest": "ਤੁਸੀਂ ਕਿੱਥੇ ਜਾਣਾ ਚਾਹੁੰਦੇ ਹੋ? ਕਰਨਾਟਕ ਦੀ ਥਾਂ ਲਿਖੋ, ਜਿਵੇਂ ਮੈਸੂਰ।",
        "ask_src": "ਤੁਸੀਂ ਕਿੱਥੋਂ ਸ਼ੁਰੂ ਕਰ ਰਹੇ ਹੋ? ਕਰਨਾਟਕ ਦੀ ਥਾਂ ਲਿਖੋ, ਜਿਵੇਂ ਬੰਗਲੌਰ।",
        "explain": "{src} ਤੋਂ {dst} ਤੱਕ ਦਾ ਸਫ਼ਰ: {summary}",
        "delay": "ਲਾਈਵ ਡੇਟਾ ਫੀਡ ਜੁੜੀ ਨਹੀਂ ਹੈ, ਇਸ ਲਈ ਦੇਰੀ ਦੀ ਪੁਸ਼ਟੀ ਨਹੀਂ ਕਰ ਸਕਦਾ। ਦਿਖਾਈ ਦੇਰੀ ਨਿਯਮ-ਆਧਾਰਿਤ ਡੈਮੋ ਅੰਦਾਜ਼ਾ ਹੈ।",
        "help": "ਮੈਂ ਕਰਨਾਟਕ ਦੀਆਂ ਥਾਵਾਂ ਵਿਚਕਾਰ ਰਸਤਾ ਦੱਸ ਸਕਦਾ ਹਾਂ। ਉਦਾਹਰਣ: ਬੰਗਲੌਰ ਤੋਂ ਮੈਸੂਰ ਘੱਟ ਤੁਰਨ ਵਾਲਾ ਰਸਤਾ।",
        "greet": "ਸਤ ਸ੍ਰੀ ਅਕਾਲ! ਮੈਂ TRANSITIQ ਸਫ਼ਰ ਸਹਾਇਕ ਹਾਂ। ਦੱਸੋ ਤੁਸੀਂ ਕਿੱਥੇ ਜਾਣਾ ਚਾਹੁੰਦੇ ਹੋ।",
    },
    "or": {
        "found": "{src} ରୁ {dst} ପର୍ଯ୍ୟନ୍ତ {n}ଟି ମାର୍ଗ ବିକଳ୍ପ ମିଳିଲା। ଏଗୁଡ଼ିକ ଡେମୋ ପରିବହନ ତଥ୍ୟରୁ।",
        "none": "{src} ରୁ {dst} ପର୍ଯ୍ୟନ୍ତ ଆପଣଙ୍କ ବର୍ତ୍ତମାନ ପସନ୍ଦ ଅନୁଯାୟୀ କୌଣସି ମାର୍ଗ ମିଳିଲା ନାହିଁ। {reason}",
        "ask_dest": "ଆପଣ କୁଆଡ଼େ ଯିବାକୁ ଚାହାନ୍ତି? କର୍ଣ୍ଣାଟକର ଏକ ସ୍ଥାନ ଲେଖନ୍ତୁ, ଯେପରି ମହୀଶୂର।",
        "ask_src": "ଆପଣ କେଉଁଠୁ ଆରମ୍ଭ କରୁଛନ୍ତି? କର୍ଣ୍ଣାଟକର ଏକ ସ୍ଥାନ ଲେଖନ୍ତୁ, ଯେପରି ବେଙ୍ଗାଲୁରୁ।",
        "explain": "{src} ରୁ {dst} ପର୍ଯ୍ୟନ୍ତ ଯାତ୍ରା: {summary}",
        "delay": "ଲାଇଭ୍ ଡାଟା ଫିଡ୍ ସଂଯୁକ୍ତ ନାହିଁ, ତେଣୁ ବିଳମ୍ବ ନିଶ୍ଚିତ କରିପାରିବି ନାହିଁ। ଦେଖାଯାଉଥିବା ବିଳମ୍ବ ନିୟମ-ଆଧାରିତ ଡେମୋ ଅନୁମାନ।",
        "help": "ମୁଁ କର୍ଣ୍ଣାଟକର ସ୍ଥାନମାନଙ୍କ ମଧ୍ୟରେ ମାର୍ଗ ଯୋଜନା କରିପାରିବି। ଉଦାହରଣ: ବେଙ୍ଗାଲୁରୁରୁ ମହୀଶୂର କମ୍ ଚାଲିବା ମାର୍ଗ।",
        "greet": "ନମସ୍କାର! ମୁଁ TRANSITIQ ଯାତ୍ରା ସହାୟକ। ଆପଣ କୁଆଡ଼େ ଯିବାକୁ ଚାହାନ୍ତି?",
    },
    "as": {
        "found": "{src} ৰ পৰা {dst} লৈ {n}টা বাটৰ বিকল্প পোৱা গ'ল। এইবোৰ ডেমো পৰিবহণ তথ্যৰ পৰা।",
        "none": "{src} ৰ পৰা {dst} লৈ আপোনাৰ বৰ্তমান পছন্দ অনুসৰি কোনো বাট পোৱা নগ'ল। {reason}",
        "ask_dest": "আপুনি ক'লৈ যাব বিচাৰে? কৰ্ণাটকৰ এটা স্থান লিখক, যেনে মহীশূৰ।",
        "ask_src": "আপুনি ক'ৰ পৰা আৰম্ভ কৰিছে? কৰ্ণাটকৰ এটা স্থান লিখক, যেনে বেংগালুৰু।",
        "explain": "{src} ৰ পৰা {dst} লৈ যাত্ৰা: {summary}",
        "delay": "লাইভ ডেটা ফিড সংযুক্ত নহয়, সেয়েহে বিলম্ব নিশ্চিত কৰিব নোৱাৰো। দেখুওৱা বিলম্ব নিয়ম-ভিত্তিক ডেমো অনুমান।",
        "help": "মই কৰ্ণাটকৰ স্থানসমূহৰ মাজত বাট পৰিকল্পনা কৰিব পাৰো। উদাহৰণ: বেংগালুৰুৰ পৰা মহীশূৰলৈ কম খোজ কঢ়া বাট।",
        "greet": "নমস্কাৰ! মই TRANSITIQ যাত্ৰা সহায়ক। আপুনি ক'লৈ যাব বিচাৰে?",
    },
}
