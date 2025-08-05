import json

# Define era run number ranges
era_ranges = {
    "2024A": (378142, 378970),
    "2024B": (378971, 379411),
    "2024C": (379412, 380252),
    "2024D": (380253, 380947),
    "2024E_v1": (380948, 381383),
    "2024E_v2": (381384, 381943),
}

# Load merged JSON
with open("Cert_Collisions2024_378981_386951_Golden.json") as f:
    merged_json = json.load(f)

# Output dict for each era
era_jsons = {era: {} for era in era_ranges}

# Split entries by era
for run_str, lumis in merged_json.items():
    run = int(run_str)
    for era, (start, end) in era_ranges.items():
        if start <= run <= end:
            era_jsons[era][run_str] = lumis
            break

# Save each era JSON
for era, data in era_jsons.items():
    if data:
        filename = f"Cert_Collisions2024_{era}_Golden.json"
        with open(filename, "w") as f:
            json.dump(data, f, indent=2)
        print(f"Saved: {filename}")

