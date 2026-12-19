"""Plausible technical specifications for generated catalog products."""
import re

WARRANTY = ["1 Year Manufacturer Warranty", "1 Year Manufacturer Warranty", "2 Years Manufacturer Warranty"]
CHIPS = {
    "Apple": ["A16 Bionic", "A17 Pro", "A15 Bionic"], "Samsung": ["Exynos 2400", "Snapdragon 8 Gen 3", "Exynos 1480"],
    "Google": ["Google Tensor G3", "Google Tensor G2"], "Xiaomi": ["Snapdragon 8 Gen 3", "Dimensity 8300", "Snapdragon 7s Gen 2"],
    "OnePlus": ["Snapdragon 8 Gen 3", "Snapdragon 7+ Gen 3", "Dimensity 9000"],
}
GENERIC_CHIPS = ["Snapdragon 7 Gen 3", "Dimensity 7200", "Snapdragon 6 Gen 1", "Dimensity 8200", "Helio G99"]
LAPTOP_CPU = {
    "Apple": ["Apple M2", "Apple M3", "Apple M3 Pro"], "Microsoft": ["Intel Core i7-1255U", "Intel Core i5-1235U"],
}
GENERIC_CPU = ["Intel Core i5-13420H", "Intel Core i7-13700H", "AMD Ryzen 5 7530U", "AMD Ryzen 7 7840HS", "Intel Core Ultra 7 155H"]
GPU = ["Intel Iris Xe", "NVIDIA GeForce RTX 3050", "NVIDIA GeForce RTX 4050", "AMD Radeon 680M", "NVIDIA GeForce RTX 4060"]


def _pick(rng, options):
    return options[rng.randrange(len(options))]


def _storage(name):
    m = re.search(r"\b(\d+GB|\d+TB)\b", name)
    return m.group(1) if m else None


def _color(name):
    m = re.search(r"\(([^)]+)\)\s*$", name)
    return m.group(1) if m else None


def build_specs(kind, name, brand, rng):
    """Return an ordered dict of specification label -> value for a product type."""
    color = _color(name)
    s = {}
    brand = brand or ""
    if kind == "phone":
        storage = _storage(name) or "128GB"
        ram = {"128GB": "6 GB", "256GB": "8 GB", "512GB": "12 GB"}.get(storage, "8 GB")
        s.update({
            "Display": _pick(rng, ['6.1" Super Retina OLED, 60Hz', '6.7" AMOLED, 120Hz', '6.5" AMOLED, 120Hz', '6.67" LTPO AMOLED, 120Hz', '6.4" AMOLED, 90Hz']),
            "Processor": _pick(rng, CHIPS.get(brand, GENERIC_CHIPS)),
            "RAM": ram, "Storage": storage,
            "Rear Camera": _pick(rng, ["48MP + 12MP + 12MP", "50MP + 12MP + 10MP", "50MP + 8MP", "108MP + 8MP + 2MP", "200MP + 12MP + 10MP"]),
            "Front Camera": _pick(rng, ["12MP", "16MP", "32MP", "10MP"]),
            "Battery": _pick(rng, ["4400 mAh, 25W fast charging", "5000 mAh, 45W fast charging", "5000 mAh, 67W fast charging", "4600 mAh, 100W fast charging"]),
            "Operating System": "iOS 17" if brand == "Apple" else _pick(rng, ["Android 14", "Android 14 (OxygenOS)", "Android 14 (One UI 6)"]),
            "Connectivity": "5G, Wi-Fi 6E, Bluetooth 5.3, NFC",
            "SIM": _pick(rng, ["Dual SIM (Nano + eSIM)", "Dual Nano SIM"]),
        })
    elif kind == "laptop":
        cfg = re.search(r"(\d+GB)/(\d+(?:GB|TB))", name)
        ram, ssd = (cfg.group(1), cfg.group(2)) if cfg else ("8GB", "512GB")
        gaming = any(k in name for k in ("Gaming", "ROG", "Legion", "Nitro", "Predator", "Victus", "Omen", "Katana", "TUF", "LOQ", "Thin GF"))
        s.update({
            "Processor": _pick(rng, LAPTOP_CPU.get(brand, GENERIC_CPU)),
            "RAM": f"{ram} {_pick(rng, ['DDR5', 'LPDDR5', 'Unified Memory'] if brand == 'Apple' else ['DDR4', 'DDR5', 'LPDDR5'])}",
            "Storage": f"{ssd} NVMe SSD",
            "Display": _pick(rng, ['14" 2.8K OLED, 90Hz', '15.6" Full HD IPS, 144Hz', '13.6" Liquid Retina', '16" QHD+ 165Hz', '14" WUXGA IPS']) if not gaming else _pick(rng, ['15.6" Full HD IPS, 144Hz', '16" QHD+ 165Hz', '16" WQXGA 240Hz']),
            "Graphics": _pick(rng, GPU[1:]) if gaming else ("Integrated Apple GPU" if brand == "Apple" else GPU[0]),
            "Battery": _pick(rng, ["Up to 10 hours", "Up to 14 hours", "Up to 18 hours", "Up to 8 hours" if gaming else "Up to 12 hours"]),
            "Operating System": "macOS Sonoma" if brand == "Apple" else "Windows 11 Home",
            "Weight": _pick(rng, ["1.24 kg", "1.4 kg", "1.6 kg", "2.3 kg" if gaming else "1.8 kg"]),
            "Ports": _pick(rng, ["2x USB-C (Thunderbolt 4), 1x USB-A, HDMI, 3.5mm", "2x USB-A, 1x USB-C, HDMI 2.1, RJ45", "USB-C x2, MagSafe, 3.5mm"] if brand == "Apple" else ["2x USB-A, 1x USB-C, HDMI 2.1, 3.5mm", "USB-C x2, USB-A x2, HDMI, RJ45"]),
        })
    elif kind == "headphones":
        s.update({
            "Type": "Over-ear, wireless", "Driver Size": _pick(rng, ["30 mm", "40 mm", "50 mm"]),
            "Noise Cancellation": _pick(rng, ["Active noise cancellation", "Hybrid ANC with ambient mode", "Passive noise isolation"]),
            "Battery Life": _pick(rng, ["Up to 30 hours", "Up to 40 hours", "Up to 60 hours", "Up to 24 hours"]),
            "Charging": _pick(rng, ["USB-C, 10 min = 5 hrs playback", "USB-C fast charge", "USB-C"]),
            "Connectivity": _pick(rng, ["Bluetooth 5.3, 3.5mm wired", "Bluetooth 5.2, multipoint", "Bluetooth 5.0 + 2.4GHz dongle"]),
            "Microphone": _pick(rng, ["Built-in beamforming mics", "Detachable boom mic", "Dual built-in mics"]),
            "Weight": _pick(rng, ["250 g", "270 g", "300 g", "320 g"]),
        })
    elif kind == "earbuds":
        s.update({
            "Type": "True wireless in-ear", "Driver Size": _pick(rng, ["10 mm", "11 mm", "12 mm"]),
            "Noise Cancellation": _pick(rng, ["Active noise cancellation", "Adaptive ANC", "Environmental noise cancellation"]),
            "Battery Life": _pick(rng, ["6 hrs (30 hrs with case)", "8 hrs (32 hrs with case)", "5 hrs (24 hrs with case)", "10 hrs (40 hrs with case)"]),
            "Charging": _pick(rng, ["USB-C + wireless charging case", "USB-C case"]),
            "Connectivity": _pick(rng, ["Bluetooth 5.3", "Bluetooth 5.2", "Bluetooth 5.3, multipoint"]),
            "Water Resistance": _pick(rng, ["IPX4", "IPX5", "IP54", "IP57"]),
            "Weight": _pick(rng, ["4.5 g per bud", "5 g per bud", "5.4 g per bud"]),
        })
    elif kind == "charger":
        w = re.search(r"(\d+)W", name)
        watts = w.group(1) + "W" if w else _pick(rng, ["20W", "30W", "45W", "65W"])
        s.update({
            "Output Power": watts, "Ports": _pick(rng, ["1x USB-C", "1x USB-C + 1x USB-A", "2x USB-C"]),
            "Technology": _pick(rng, ["GaN III", "GaN II", "Power Delivery 3.0", "Power Delivery + PPS"]),
            "Input": "100-240V AC, 50/60Hz", "Protection": "Over-voltage, over-current and temperature protection",
            "Compatibility": "Phones, tablets, laptops and accessories",
            "Dimensions": _pick(rng, ["38 x 38 x 28 mm", "42 x 42 x 30 mm", "52 x 52 x 30 mm"]),
        })
    elif kind == "powerbank":
        m = re.search(r"(\d+)[ ]?K\b|(\d{4,5})", name)
        cap = (m.group(1) + "000" if m and m.group(1) else (m.group(2) if m and m.group(2) else None)) or _pick(rng, ["10000", "20000"])
        s.update({
            "Capacity": f"{cap} mAh", "Output": _pick(rng, ["22.5W max", "45W max (USB-C PD)", "65W max (USB-C PD)", "18W max"]),
            "Ports": _pick(rng, ["1x USB-C, 2x USB-A", "2x USB-C, 1x USB-A", "1x USB-C, 1x USB-A"]),
            "Input": "USB-C, 18W", "Battery Type": "Lithium-polymer",
            "Safety": "Overcharge, short-circuit and temperature protection",
            "Weight": _pick(rng, ["210 g", "250 g", "350 g", "450 g"]),
        })
    elif kind == "watch":
        s.update({
            "Display": _pick(rng, ['1.4" AMOLED always-on', '1.8" AMOLED', '1.96" Retina LTPO', '1.39" AMOLED']),
            "Battery Life": _pick(rng, ["Up to 2 days", "Up to 7 days", "Up to 14 days", "Up to 18 hours"]),
            "Health Tracking": "Heart rate, SpO2, sleep and stress",
            "Sports Modes": _pick(rng, ["100+", "60+", "150+"]),
            "Water Resistance": _pick(rng, ["5 ATM", "IP68", "50 m", "10 ATM"]),
            "Connectivity": _pick(rng, ["Bluetooth 5.3, GPS", "Bluetooth calling, GPS", "Bluetooth 5.2, NFC, GPS"]),
            "Compatibility": "iOS 16+" if brand == "Apple" else "Android 9+ / iOS 15+",
            "Strap": _pick(rng, ["Silicone", "Fluoroelastomer", "Stainless steel", "Leather"]),
        })
    elif kind == "camera":
        action = brand in ("GoPro", "Insta360")
        s.update({
            "Sensor": _pick(rng, ["1/1.9-inch CMOS", "1/2.3-inch CMOS"]) if action else _pick(rng, ["24.2MP APS-C CMOS", "26.1MP APS-C BSI", "33MP Full-Frame", "45MP Full-Frame", "20.1MP 1-inch"]),
            "Video": _pick(rng, ["5.3K at 60fps", "4K at 120fps", "5.7K at 30fps"]) if action else _pick(rng, ["4K at 30fps", "4K at 60fps", "6K at 30fps", "Full HD at 120fps"]),
            "Autofocus": "Fast hybrid autofocus" if not action else "Hyper-smooth tracking",
            "Stabilization": _pick(rng, ["HyperSmooth 6.0", "FlowState", "5-axis in-body stabilization"]) if action else _pick(rng, ["5-axis in-body stabilization", "Optical image stabilization", "Digital stabilization"]),
            "Display": _pick(rng, ['3.0" vari-angle touchscreen', '3.2" tilting touchscreen', '2.27" rear touchscreen']) if not action else '2.27" rear + 1.4" front',
            "Connectivity": "Wi-Fi, Bluetooth, USB-C",
            "Battery": _pick(rng, ["1250 mAh, ~300 shots", "1900 mAh, ~400 shots", "1720 mAh, ~70 min video"]),
            "Weight": _pick(rng, ["400 g", "550 g", "154 g", "650 g"]) if not action else _pick(rng, ["154 g", "158 g", "72 g"]),
        })
    elif kind == "drone":
        s.update({
            "Camera": _pick(rng, ["48MP, 4K/60fps", "4K/100fps HDR", "1/1.3-inch CMOS, 4K"]),
            "Flight Time": _pick(rng, ["Up to 34 minutes", "Up to 38 minutes", "Up to 31 minutes"]),
            "Range": _pick(rng, ["10 km", "12 km", "20 km"]), "Weight": _pick(rng, ["249 g", "248 g", "720 g"]),
            "Gimbal": "3-axis mechanical", "Obstacle Sensing": _pick(rng, ["Omnidirectional", "Forward, backward and downward", "Tri-directional"]),
            "Max Speed": _pick(rng, ["16 m/s", "21 m/s", "19 m/s"]),
        })
    elif kind == "controller":
        s.update({
            "Connectivity": _pick(rng, ["Bluetooth 5.1 + USB-C", "2.4GHz wireless + Bluetooth", "Wired USB-C"]),
            "Compatibility": _pick(rng, ["PS5, PC, Mobile", "Xbox, PC, Android", "Switch, PC, Android, iOS"]),
            "Battery Life": _pick(rng, ["Up to 12 hours", "Up to 20 hours", "Up to 40 hours"]),
            "Triggers": _pick(rng, ["Adaptive triggers", "Hall-effect triggers", "Impulse triggers"]),
            "Haptics": _pick(rng, ["Dual haptic motors", "HD rumble", "Standard rumble"]),
            "Weight": _pick(rng, ["280 g", "290 g", "250 g"]),
        })
    elif kind == "console":
        s.update({
            "Storage": _pick(rng, ["1TB custom SSD", "825GB custom SSD", "512GB custom SSD", "2TB custom SSD"]),
            "Resolution": _pick(rng, ["Up to 4K at 120fps", "Up to 1440p at 120fps", "Up to 8K output"]),
            "CPU": _pick(rng, ["8-core AMD Zen 2", "8-core AMD Zen 2 (custom)"]), "GPU": _pick(rng, ["10.3 TFLOPS RDNA 2", "12 TFLOPS RDNA 2", "4 TFLOPS RDNA 2"]),
            "Optical Drive": _pick(rng, ["4K UHD Blu-ray", "Digital only"]),
            "Connectivity": "Wi-Fi 6, Bluetooth 5.1, HDMI 2.1, USB-C", "Included": "1 wireless controller, HDMI cable, power cable",
        })
    elif kind == "mouse":
        s.update({
            "Sensor": _pick(rng, ["Optical, up to 25,600 DPI", "Optical, up to 8,000 DPI", "HERO 25K"]),
            "Buttons": _pick(rng, ["6 programmable", "8 programmable", "11 programmable"]),
            "Connectivity": _pick(rng, ["2.4GHz wireless + Bluetooth", "Wired USB-A", "Wireless 2.4GHz"]),
            "Battery Life": _pick(rng, ["Up to 70 hours", "Up to 95 hours", "Up to 250 hours", "Wired (no battery)"]),
            "Polling Rate": _pick(rng, ["1000 Hz", "2000 Hz", "4000 Hz"]), "Weight": _pick(rng, ["63 g", "75 g", "89 g", "99 g"]),
            "Lighting": _pick(rng, ["RGB", "Single-color LED", "None"]),
        })
    elif kind == "keyboard":
        s.update({
            "Switch Type": _pick(rng, ["Mechanical, red (linear)", "Mechanical, brown (tactile)", "Mechanical, blue (clicky)", "Low-profile scissor"]),
            "Layout": _pick(rng, ["Full-size, 104 keys", "Tenkeyless, 87 keys", "75%, 84 keys", "65%, 68 keys"]),
            "Connectivity": _pick(rng, ["Bluetooth 5.1 + USB-C wired", "2.4GHz + Bluetooth + wired", "Wired USB-C"]),
            "Backlight": _pick(rng, ["Per-key RGB", "White LED", "RGB"]), "Hot-swappable": _pick(rng, ["Yes", "No"]),
            "Battery": _pick(rng, ["4000 mAh, up to 200 hours", "Wired (no battery)", "1500 mAh, up to 40 hours"]),
            "Compatibility": "Windows, macOS, Android, iOS",
        })
    elif kind == "speaker":
        s.update({
            "Audio": _pick(rng, ["Full-range driver with passive radiator", "2 x 15W stereo drivers", "360° sound with 3 drivers"]),
            "Voice Assistant": "Apple Siri" if brand == "Apple" else ("Google Assistant" if brand == "Google" else "Amazon Alexa"),
            "Connectivity": "Wi-Fi 5 / 6, Bluetooth 5.0", "Smart Home": "Works with Matter, Zigbee and Thread devices",
            "Microphones": _pick(rng, ["4 far-field microphones", "Mic mute switch, 4 mics", "3 far-field microphones"]),
            "Power": _pick(rng, ["USB-C 15W", "Mains power adapter", "Built-in battery, 10 hrs"]),
            "Dimensions": _pick(rng, ["100 x 100 x 88 mm", "144 x 144 x 133 mm", "76 x 76 x 66 mm"]),
        })
    elif kind == "bulb":
        s.update({
            "Wattage": _pick(rng, ["9W", "10W", "12W"]), "Brightness": _pick(rng, ["806 lumens", "1055 lumens", "800 lumens"]),
            "Colors": _pick(rng, ["16 million colors + tunable white", "Tunable white 2700-6500K", "RGBCW"]),
            "Base": "E27 / B22", "Connectivity": _pick(rng, ["Wi-Fi 2.4GHz", "Bluetooth + Wi-Fi", "Zigbee"]),
            "Voice Control": "Alexa, Google Assistant", "Lifespan": "25,000 hours",
        })
    elif kind == "plug":
        s.update({
            "Rating": _pick(rng, ["10A / 2300W", "16A / 3680W", "10A"]), "Connectivity": _pick(rng, ["Wi-Fi 2.4GHz", "Wi-Fi + Bluetooth", "Zigbee"]),
            "Energy Monitoring": _pick(rng, ["Yes", "No"]), "Voice Control": "Alexa, Google Assistant",
            "Features": "Schedules, timers and away mode", "Dimensions": _pick(rng, ["56 x 40 x 40 mm", "62 x 45 x 45 mm"]),
        })
    elif kind == "securitycam":
        s.update({
            "Resolution": _pick(rng, ["1080p Full HD", "2K (3MP)", "2K QHD", "4MP"]),
            "Night Vision": _pick(rng, ["Infrared up to 10 m", "Color night vision", "Infrared up to 12 m"]),
            "Field of View": _pick(rng, ["110°", "130°", "360° pan / 114° tilt"]),
            "Audio": "Two-way talk with noise reduction", "Detection": "Motion, person and sound alerts",
            "Storage": _pick(rng, ["microSD up to 256GB + cloud", "microSD up to 512GB", "Cloud subscription"]),
            "Connectivity": "Wi-Fi 2.4GHz", "Power": _pick(rng, ["USB 5V adapter", "Battery rechargeable", "Wired DC"]),
        })
    if color:
        s["Color"] = color
    s["Brand"] = brand or "—"
    s["Warranty"] = _pick(rng, WARRANTY)
    return s
