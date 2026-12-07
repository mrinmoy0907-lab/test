"""
Reference geography of Delhi used to anchor the simulated layers.

Sources
-------
* NCT Delhi boundary & 290 MCD wards : DataMeet Municipal_Spatial_Data (open community data)
  -> data/open_source/delhi_boundary.geojson, delhi_wards.geojson
* Railway stations                   : DataMeet railways (open)  -> railway_stations_delhi.geojson
* Below: APPROXIMATE alignments / locations compiled from publicly known maps
  (OpenStreetMap, DMRC route map, DJB STP list). They are illustrative and
  must be replaced by the department layers of the PMGS portal
  ("Metro Station and metro Route", "STP", "1976 DMP Natural Drains", ...).
"""

# River Yamuna centre line (Palla -> Jaitpur), lon/lat
YAMUNA = [(77.212, 28.880), (77.218, 28.840), (77.222, 28.800), (77.228, 28.760),
          (77.232, 28.728), (77.240, 28.705), (77.247, 28.680), (77.252, 28.655),
          (77.255, 28.630), (77.262, 28.605), (77.268, 28.585), (77.285, 28.560),
          (77.303, 28.540), (77.318, 28.520), (77.333, 28.500), (77.345, 28.480)]

# Major natural drains (1976 DMP) - name, class, outfall, coords
DRAINS = [
    ("Najafgarh Drain (Sahibi)", "Major", "Yamuna at Wazirabad d/s",
     [(76.840, 28.540), (76.900, 28.565), (76.960, 28.600), (77.010, 28.625), (77.050, 28.650),
      (77.090, 28.675), (77.130, 28.700), (77.170, 28.712), (77.205, 28.716), (77.236, 28.712)]),
    ("Supplementary Drain", "Major", "Najafgarh Drain",
     [(77.060, 28.790), (77.100, 28.760), (77.140, 28.740), (77.180, 28.728), (77.215, 28.718)]),
    ("Shahdara Drain", "Major", "Yamuna at Okhla d/s",
     [(77.315, 28.705), (77.312, 28.670), (77.305, 28.630), (77.300, 28.590), (77.302, 28.550)]),
    ("Barapullah Drain", "Major", "Yamuna",
     [(77.180, 28.545), (77.205, 28.565), (77.230, 28.580), (77.255, 28.588), (77.268, 28.590)]),
    ("Kushak Nallah", "Minor", "Barapullah Drain",
     [(77.215, 28.530), (77.225, 28.555), (77.230, 28.578)]),
    ("Sunehri Pul Nallah", "Minor", "Barapullah Drain",
     [(77.225, 28.600), (77.240, 28.592), (77.255, 28.588)]),
    ("Tughlakabad Drain", "Minor", "Yamuna",
     [(77.250, 28.505), (77.280, 28.520), (77.305, 28.530)]),
    ("Mungeshpur Drain", "Minor", "Supplementary Drain",
     [(76.990, 28.830), (77.020, 28.810), (77.060, 28.790)]),
    ("Palam Drain", "Minor", "Najafgarh Drain",
     [(77.080, 28.560), (77.075, 28.600), (77.070, 28.640), (77.060, 28.655)]),
    ("Civil Mill Drain", "Minor", "Yamuna",
     [(77.200, 28.665), (77.225, 28.660), (77.245, 28.660)]),
    ("Sahibabad Drain", "Minor", "Shahdara Drain",
     [(77.345, 28.680), (77.330, 28.672), (77.312, 28.668)]),
    ("Kailash Nagar Drain", "Minor", "Yamuna",
     [(77.258, 28.680), (77.272, 28.668), (77.285, 28.660)]),
    ("Bawana Escape", "Minor", "Supplementary Drain",
     [(77.030, 28.800), (77.050, 28.785), (77.070, 28.775)]),
    ("Dhansa Drain", "Minor", "Najafgarh Drain",
     [(76.860, 28.600), (76.900, 28.590), (76.940, 28.590)]),
]

# DJB Sewage Treatment Plants (approx location). Capacities are SIMULATED.
STPS = [
    ("Okhla STP", 77.288, 28.540), ("Coronation Pillar STP", 77.198, 28.726), ("Rithala STP", 77.103, 28.726),
    ("Keshopur STP", 77.079, 28.643), ("Yamuna Vihar STP", 77.272, 28.700), ("Kondli STP", 77.322, 28.612),
    ("Delhi Gate STP", 77.245, 28.640), ("Sen Nursing Home STP", 77.248, 28.578), ("Ghitorni STP", 77.150, 28.492),
    ("Vasant Kunj STP", 77.160, 28.528), ("Mehrauli STP", 77.180, 28.515), ("Narela STP", 77.098, 28.842),
    ("Najafgarh STP", 76.982, 28.608), ("Nilothi STP", 77.048, 28.652), ("Pappankalan STP", 77.052, 28.602),
    ("Rohini STP", 77.122, 28.735), ("Molarband STP", 77.305, 28.500), ("Kapashera STP", 77.082, 28.528),
    ("Chilla STP", 77.302, 28.595), ("Bhalswa STP", 77.165, 28.742),
]

# DSIIDC industrial areas (approx centroid, radius m)
INDUSTRIAL = [
    ("Bawana Industrial Area", 77.045, 28.790, 1400), ("Narela Industrial Area", 77.100, 28.830, 1100),
    ("Nangloi Industrial Area", 77.060, 28.670, 600), ("Jhilmil Industrial Area", 77.312, 28.676, 500),
    ("Patparganj Industrial Area", 77.312, 28.636, 500), ("Badali Industrial Area", 77.135, 28.745, 600),
    ("Okhla Industrial Area", 77.272, 28.530, 1100), ("Mayapuri Industrial Area", 77.125, 28.635, 650),
    ("Wazirpur Industrial Area", 77.165, 28.700, 500), ("Mundka Industrial Area", 77.020, 28.685, 650),
]

# Delhi Ridge / forest (approx ellipses: name, lon, lat, rx_m, ry_m)
RIDGE = [
    ("Northern Ridge", 77.217, 28.688, 900, 1300),
    ("Central Ridge", 77.170, 28.625, 1800, 2400),
    ("South Central Ridge (Sanjay Van)", 77.170, 28.535, 1300, 1600),
    ("Southern Ridge / Asola Bhatti WLS", 77.230, 28.465, 4200, 2600),
    ("Southern Ridge (Mehrauli-Ghitorni)", 77.150, 28.475, 2200, 1700),
]

# ASI centrally protected monuments (subset)
ASI = [
    ("Red Fort", 77.2410, 28.6562), ("Qutub Minar", 77.1855, 28.5245), ("Humayun's Tomb", 77.2507, 28.5933),
    ("Purana Qila", 77.2437, 28.6096), ("Jantar Mantar", 77.2167, 28.6271), ("Safdarjung Tomb", 77.2106, 28.5894),
    ("Tughlakabad Fort", 77.2615, 28.5157), ("Hauz Khas Complex", 77.1940, 28.5537), ("Lodhi Garden Tombs", 77.2197, 28.5931),
    ("Feroz Shah Kotla", 77.2453, 28.6358), ("Jama Masjid", 77.2334, 28.6507), ("Sultan Ghari", 77.1203, 28.5110),
]

# Metro lines: (line, colour, phase, [(station, lon, lat), ...]) - approx positions
METRO = [
 ("Red", "#e4002b", "I", [("Rithala", 77.1089, 28.7208), ("Rohini West", 77.1153, 28.7149), ("Rohini East", 77.1260, 28.7076),
   ("Pitampura", 77.1323, 28.7030), ("Kohat Enclave", 77.1406, 28.6982), ("Netaji Subhash Place", 77.1522, 28.6957),
   ("Keshav Puram", 77.1615, 28.6887), ("Kanhaiya Nagar", 77.1647, 28.6823), ("Inderlok", 77.1702, 28.6733),
   ("Shastri Nagar", 77.1817, 28.6702), ("Pratap Nagar", 77.1979, 28.6666), ("Pul Bangash", 77.2066, 28.6666),
   ("Tis Hazari", 77.2164, 28.6671), ("Kashmere Gate", 77.2280, 28.6675), ("Shastri Park", 77.2504, 28.6683),
   ("Seelampur", 77.2672, 28.6703), ("Welcome", 77.2778, 28.6720), ("Shahdara", 77.2895, 28.6735),
   ("Mansarovar Park", 77.2958, 28.6755), ("Jhilmil", 77.3125, 28.6759), ("Dilshad Garden", 77.3216, 28.6760)]),
 ("Yellow", "#ffcd00", "I", [("Samaypur Badli", 77.1388, 28.7448), ("Rohini Sector 18-19", 77.1385, 28.7383),
   ("Haiderpur Badli Mor", 77.1496, 28.7298), ("Jahangirpuri", 77.1626, 28.7259), ("Adarsh Nagar", 77.1704, 28.7165),
   ("Azadpur", 77.1807, 28.7073), ("Model Town", 77.1937, 28.7028), ("GTB Nagar", 77.2066, 28.6975),
   ("Vishwavidyalaya", 77.2148, 28.6950), ("Vidhan Sabha", 77.2224, 28.6880), ("Civil Lines", 77.2250, 28.6768),
   ("Kashmere Gate", 77.2280, 28.6675), ("Chandni Chowk", 77.2301, 28.6577), ("Chawri Bazar", 77.2264, 28.6494),
   ("New Delhi", 77.2219, 28.6430), ("Rajiv Chowk", 77.2195, 28.6328), ("Patel Chowk", 77.2141, 28.6229),
   ("Central Secretariat", 77.2117, 28.6149), ("Udyog Bhawan", 77.2122, 28.6113), ("Lok Kalyan Marg", 77.2122, 28.5975),
   ("Jor Bagh", 77.2120, 28.5874), ("INA", 77.2101, 28.5753), ("AIIMS", 77.2079, 28.5684), ("Green Park", 77.2073, 28.5594),
   ("Hauz Khas", 77.2066, 28.5434), ("Malviya Nagar", 77.2056, 28.5281), ("Saket", 77.2017, 28.5206),
   ("Qutab Minar", 77.1863, 28.5130), ("Chhattarpur", 77.1747, 28.5067), ("Sultanpur", 77.1613, 28.4994),
   ("Ghitorni", 77.1489, 28.4941), ("Arjan Garh", 77.1257, 28.4807)]),
 ("Blue", "#0072ce", "I/II", [("Dwarka Sector 21", 77.0585, 28.5523), ("Dwarka Sector 8", 77.0707, 28.5657),
   ("Dwarka Sector 9", 77.0644, 28.5743), ("Dwarka Sector 10", 77.0573, 28.5813), ("Dwarka Sector 11", 77.0494, 28.5864),
   ("Dwarka Sector 12", 77.0409, 28.5921), ("Dwarka Sector 13", 77.0339, 28.5970), ("Dwarka Sector 14", 77.0258, 28.6022),
   ("Dwarka", 77.0331, 28.6155), ("Dwarka Mor", 77.0330, 28.6192), ("Nawada", 77.0451, 28.6203),
   ("Uttam Nagar West", 77.0557, 28.6216), ("Uttam Nagar East", 77.0650, 28.6253), ("Janakpuri West", 77.0786, 28.6294),
   ("Janakpuri East", 77.0868, 28.6331), ("Tilak Nagar", 77.0966, 28.6368), ("Subhash Nagar", 77.1072, 28.6403),
   ("Tagore Garden", 77.1124, 28.6440), ("Rajouri Garden", 77.1227, 28.6492), ("Ramesh Nagar", 77.1313, 28.6527),
   ("Moti Nagar", 77.1428, 28.6578), ("Kirti Nagar", 77.1508, 28.6555), ("Shadipur", 77.1584, 28.6516),
   ("Patel Nagar", 77.1691, 28.6447), ("Rajendra Place", 77.1781, 28.6424), ("Karol Bagh", 77.1903, 28.6439),
   ("Jhandewalan", 77.2001, 28.6443), ("Ramakrishna Ashram Marg", 77.2088, 28.6392), ("Rajiv Chowk", 77.2195, 28.6328),
   ("Barakhamba Road", 77.2244, 28.6297), ("Mandi House", 77.2343, 28.6258), ("Supreme Court", 77.2432, 28.6237),
   ("Indraprastha", 77.2502, 28.6205), ("Yamuna Bank", 77.2679, 28.6233), ("Akshardham", 77.2790, 28.6180),
   ("Mayur Vihar-I", 77.2894, 28.6045), ("Mayur Vihar Extension", 77.2945, 28.5942), ("New Ashok Nagar", 77.3020, 28.5893)]),
 ("Blue (Vaishali)", "#0072ce", "II", [("Yamuna Bank", 77.2679, 28.6233), ("Laxmi Nagar", 77.2775, 28.6305),
   ("Nirman Vihar", 77.2870, 28.6366), ("Preet Vihar", 77.2950, 28.6418), ("Karkarduma", 77.3057, 28.6485),
   ("Anand Vihar ISBT", 77.3155, 28.6505)]),
 ("Violet", "#8a2be2", "II/III", [("Kashmere Gate", 77.2280, 28.6675), ("Lal Quila", 77.2361, 28.6566),
   ("Jama Masjid", 77.2370, 28.6497), ("Delhi Gate", 77.2402, 28.6403), ("ITO", 77.2408, 28.6280),
   ("Mandi House", 77.2343, 28.6258), ("Janpath", 77.2195, 28.6253), ("Central Secretariat", 77.2117, 28.6149),
   ("Khan Market", 77.2276, 28.6010), ("JLN Stadium", 77.2341, 28.5904), ("Jangpura", 77.2456, 28.5841),
   ("Lajpat Nagar", 77.2365, 28.5707), ("Moolchand", 77.2343, 28.5643), ("Kailash Colony", 77.2420, 28.5550),
   ("Nehru Place", 77.2513, 28.5513), ("Kalkaji Mandir", 77.2585, 28.5498), ("Govind Puri", 77.2643, 28.5440),
   ("Harkesh Nagar Okhla", 77.2758, 28.5432), ("Jasola Apollo", 77.2833, 28.5381), ("Sarita Vihar", 77.2888, 28.5285),
   ("Mohan Estate", 77.3013, 28.5206), ("Tughlakabad", 77.3061, 28.5072), ("Badarpur Border", 77.3085, 28.4934)]),
 ("Green", "#00a650", "II/III", [("Inderlok", 77.1702, 28.6733), ("Ashok Park Main", 77.1550, 28.6716),
   ("Punjabi Bagh", 77.1450, 28.6721), ("Shivaji Park", 77.1365, 28.6782), ("Madipur", 77.1229, 28.6791),
   ("Paschim Vihar East", 77.1121, 28.6797), ("Paschim Vihar West", 77.1020, 28.6797), ("Peeragarhi", 77.0934, 28.6797),
   ("Udyog Nagar", 77.0830, 28.6836), ("Surajmal Stadium", 77.0730, 28.6853), ("Nangloi", 77.0656, 28.6830),
   ("Nangloi Railway Station", 77.0566, 28.6843), ("Rajdhani Park", 77.0440, 28.6863), ("Mundka", 77.0310, 28.6826),
   ("Mundka Industrial Area", 77.0186, 28.6829), ("Ghevra", 77.0027, 28.6835), ("Tikri Kalan", 76.9848, 28.6869),
   ("Tikri Border", 76.9637, 28.6902)]),
 ("Pink", "#e75480", "III", [("Majlis Park", 77.1810, 28.7244), ("Azadpur", 77.1807, 28.7073),
   ("Shalimar Bagh", 77.1641, 28.7020), ("Netaji Subhash Place", 77.1522, 28.6957), ("Shakurpur", 77.1497, 28.6865),
   ("Punjabi Bagh West", 77.1406, 28.6711), ("ESI Hospital", 77.1278, 28.6593), ("Rajouri Garden", 77.1227, 28.6492),
   ("Mayapuri", 77.1305, 28.6370), ("Naraina Vihar", 77.1393, 28.6275), ("Delhi Cantt", 77.1373, 28.6000),
   ("Durgabai Deshmukh South Campus", 77.1675, 28.5893), ("Moti Bagh", 77.1830, 28.5812),
   ("Bhikaji Cama Place", 77.1868, 28.5707), ("Sarojini Nagar", 77.1990, 28.5730), ("INA", 77.2101, 28.5753),
   ("South Extension", 77.2215, 28.5687), ("Lajpat Nagar", 77.2365, 28.5707), ("Vinobapuri", 77.2453, 28.5654),
   ("Ashram", 77.2551, 28.5718), ("Sarai Kale Khan Nizamuddin", 77.2580, 28.5890), ("Mayur Vihar-I", 77.2894, 28.6045),
   ("Mayur Vihar Pocket I", 77.2969, 28.6107), ("Trilokpuri Sanjay Lake", 77.3083, 28.6136),
   ("East Vinod Nagar", 77.3051, 28.6223), ("Mandawali", 77.3011, 28.6261), ("IP Extension", 77.3110, 28.6305),
   ("Anand Vihar ISBT", 77.3155, 28.6505), ("Karkarduma", 77.3057, 28.6485), ("Karkarduma Court", 77.3022, 28.6566),
   ("Krishna Nagar", 77.2840, 28.6599), ("East Azad Nagar", 77.2826, 28.6647), ("Welcome", 77.2778, 28.6720),
   ("Jaffrabad", 77.2760, 28.6803), ("Maujpur", 77.2784, 28.6891), ("Gokulpuri", 77.2849, 28.7015),
   ("Johri Enclave", 77.2904, 28.7123), ("Shiv Vihar", 77.2969, 28.7213)]),
 ("Magenta", "#cc338b", "III", [("Janakpuri West", 77.0786, 28.6294), ("Dabri Mor", 77.0802, 28.6155),
   ("Dashrath Puri", 77.0811, 28.6020), ("Palam", 77.0864, 28.5915), ("Sadar Bazar Cantonment", 77.1095, 28.5778),
   ("Terminal 1 IGI Airport", 77.1222, 28.5649), ("Shankar Vihar", 77.1385, 28.5641), ("Vasant Vihar", 77.1601, 28.5577),
   ("Munirka", 77.1718, 28.5571), ("RK Puram", 77.1844, 28.5627), ("IIT Delhi", 77.1975, 28.5527),
   ("Hauz Khas", 77.2066, 28.5434), ("Panchsheel Park", 77.2193, 28.5425), ("Chirag Delhi", 77.2263, 28.5377),
   ("Greater Kailash", 77.2380, 28.5420), ("Nehru Enclave", 77.2453, 28.5446), ("Kalkaji Mandir", 77.2585, 28.5498),
   ("Okhla NSIC", 77.2675, 28.5547), ("Sukhdev Vihar", 77.2777, 28.5571), ("Jamia Millia Islamia", 77.2862, 28.5612),
   ("Okhla Vihar", 77.2958, 28.5624), ("Jasola Vihar Shaheen Bagh", 77.2985, 28.5482), ("Kalindi Kunj", 77.3110, 28.5450)]),
 ("Airport Express", "#f7941d", "II", [("New Delhi", 77.2219, 28.6430), ("Shivaji Stadium", 77.2105, 28.6290),
   ("Dhaula Kuan", 77.1625, 28.5918), ("Delhi Aerocity", 77.1206, 28.5487), ("IGI Airport T3", 77.0869, 28.5561),
   ("Dwarka Sector 21", 77.0585, 28.5523)]),
 ("Grey", "#9e9e9e", "III", [("Dwarka", 77.0331, 28.6155), ("Nangli", 77.0118, 28.6116), ("Najafgarh", 76.9858, 28.6127),
   ("Dhansa Bus Stand", 76.9728, 28.6098)]),
 ("Golden (Phase IV, U/C)", "#c9a227", "IV", [("Aerocity", 77.1206, 28.5487), ("Mahipalpur", 77.1290, 28.5440),
   ("Vasant Kunj Sector D", 77.1530, 28.5260), ("Chhattarpur Mandir", 77.1780, 28.5010), ("IGNOU", 77.2020, 28.4960),
   ("Neb Sarai", 77.2080, 28.5080), ("Saket G Block", 77.2120, 28.5180), ("Pushp Vihar", 77.2200, 28.5240),
   ("Saket District Centre", 77.2140, 28.5300), ("Khanpur", 77.2380, 28.5070), ("Sangam Vihar", 77.2470, 28.5000),
   ("Tughlakabad Station", 77.2850, 28.5000)]),
]

RRTS = [("Sarai Kale Khan RRTS", 77.2585, 28.5875, "Delhi-Meerut"), ("New Ashok Nagar RRTS", 77.3030, 28.5885, "Delhi-Meerut"),
        ("Anand Vihar RRTS", 77.3165, 28.6495, "Delhi-Meerut"), ("Jangpura RRTS (proposed)", 77.2470, 28.5830, "Delhi-Alwar"),
        ("Munirka RRTS (proposed)", 77.1730, 28.5560, "Delhi-Alwar"), ("Aerocity RRTS (proposed)", 77.1210, 28.5500, "Delhi-Alwar"),
        ("Kashmere Gate RRTS (proposed)", 77.2290, 28.6680, "Delhi-Panipat"), ("Mukarba Chowk RRTS (proposed)", 77.1480, 28.7350, "Delhi-Panipat")]

# Dense urban cores (lon, lat, weight, sigma_km) used for population / built-up surfaces
CORES = [(77.220, 28.640, 1.00, 5.0), (77.290, 28.660, 0.95, 4.0), (77.120, 28.690, 0.85, 5.0),
         (77.090, 28.630, 0.85, 4.5), (77.230, 28.560, 0.80, 4.5), (77.040, 28.590, 0.65, 3.5),
         (77.170, 28.720, 0.80, 4.0), (77.300, 28.700, 0.90, 3.0), (77.300, 28.600, 0.85, 3.5)]

# Known major waste dumpsites
DUMPSITES = [("Ghazipur Landfill", 77.3270, 28.6240, 28.0, 65), ("Bhalswa Landfill", 77.1600, 28.7390, 21.0, 55),
             ("Okhla Landfill", 77.2830, 28.5100, 18.0, 50)]
