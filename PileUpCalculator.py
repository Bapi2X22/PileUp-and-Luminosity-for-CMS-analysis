#!/usr/bin/env python3
import os
import subprocess
import re
from glob import glob
import argparse
import ROOT

parser = argparse.ArgumentParser(description="Calculate pileup histograms per era for a given year.")
parser.add_argument("--year", required=True, type=str, help="Year (e.g. 2022 or 2024)")
parser.add_argument("--verbose", action="store_true", help="Enable verbose output")
args = parser.parse_args()

# Set directory suffix and base directory
dir_suffix = f"Collisions{args.year[-2:]}"
base_dir = f"/eos/home-c/cmsdqm/www/CAF/certification/{dir_suffix}"

# Accept only Golden JSON files
json_files = sorted(
    glob(os.path.join(base_dir, f"Cert_Collisions{args.year}_era*_*_Golden.json")) +
    glob(os.path.join(base_dir, f"{args.year}[A-Z]_Golden.json"))
)

if not json_files:
    print(f"No Golden JSON files found in {base_dir}")
    exit(1)

# Era to pileup subdir mapping
era_to_pileup_dir = {
    "B": "BCD", "C": "BCD", "D": "BCD",
    "E": "BCDEFG", "F": "BCDEFG", "G": "BCDEFG",
    "H": "H"
}

print(f"\nFound {len(json_files)} Golden JSON files...")

# Output file
os.makedirs("pileup_histos", exist_ok=True)
final_output = ROOT.TFile(f"pileup_histos/pileup_{args.year}_Golden.root", "RECREATE")

for json_file in json_files:
    basename = os.path.basename(json_file)

    # Match old style: Cert_Collisions2022_eraE_359022_360331_Golden.json
    match_old = re.match(rf"Cert_Collisions{args.year}_era([A-Z])_\d+_\d+_Golden\.json", basename)
    # Match new style: 2024B_Golden.json
    match_new = re.match(rf"{args.year}([A-Z])_Golden\.json", basename)

    if match_old:
        era = match_old.group(1)
    elif match_new:
        era = match_new.group(1)
    else:
        print(f"Cannot parse era from {basename}, skipping.")
        continue

    pileup_subdir = era_to_pileup_dir.get(era)
    if not pileup_subdir:
        print(f"No pileup mapping found for era {era}, skipping.")
        continue

    pileup_json = os.path.join(base_dir, "PileUp", pileup_subdir, "pileup_JSON.txt")
    tmp_output = f"tmp_{args.year}_era{era}.root"

    cmd = [
        "./pileupCalc.py",
        "-i", json_file,
        "--inputLumiJSON", pileup_json,
        "--calcMode", "true",
        "--minBiasXsec", "69200",
        "--maxPileupBin", "100",
        "--numPileupBins", "100",
        tmp_output
    ]

    print(f"\nProcessing Era {era}...")

    try:
        if args.verbose:
            print("Running:", " ".join(cmd))
            subprocess.run(cmd, check=True)
        else:
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(f"Saved temporary output: {tmp_output}")
    except subprocess.CalledProcessError:
        print(f"pileupCalc.py failed for {json_file}")
        continue

    # Copy histogram into final ROOT file
    tmp_file = ROOT.TFile(tmp_output)
    keys = [k.GetName() for k in tmp_file.GetListOfKeys()]
    if not keys:
        print(f"No histograms found in {tmp_output}")
        continue

    final_output.mkdir(f"era{era}")
    final_output.cd(f"era{era}")
    for key in keys:
        hist = tmp_file.Get(key)
        hist.SetName(f"{key}")
        hist.Write()
    tmp_file.Close()
    os.remove(tmp_output)

final_output.Close()
print(f"\nFinal output: pileup_histos/pileup_{args.year}_Golden.root with separate directories for each era.")

# Save plots
output_plot_dir = f"/eos/user/b/bbapi/www/PileUp/plots_{args.year}"
os.makedirs(output_plot_dir, exist_ok=True)

# Re-open the final ROOT file to draw
final_output = ROOT.TFile(f"pileup_histos/pileup_{args.year}_Golden.root", "READ")

for era_key in final_output.GetListOfKeys():
    era_dir = final_output.Get(era_key.GetName())
    final_output.cd(era_key.GetName())

    for hist_key in era_dir.GetListOfKeys():
        hist = era_dir.Get(hist_key.GetName())
        canvas = ROOT.TCanvas("c", "", 800, 600)    
        hist.SetTitle(f"{era_key.GetName()} - {hist.GetName()}")
        hist.GetXaxis().SetTitle("Pileup")
        hist.GetYaxis().SetTitle("Events")
        hist.Draw("hist")

        for ext in ["png", "pdf"]:
            out_path = os.path.join(output_plot_dir, f"{era_key.GetName()}_{hist.GetName()}.{ext}")
            canvas.SaveAs(out_path)

        canvas.Close()

print(f"\nSaved all histograms as PNG and PDF in: {output_plot_dir}")


# Overlay all pileup histograms
canvas = ROOT.TCanvas("c_overlay", "", 800, 600)
legend = ROOT.TLegend(0.65, 0.6, 0.88, 0.88)
colors = [ROOT.kRed, ROOT.kBlue, ROOT.kGreen+2, ROOT.kMagenta, ROOT.kOrange+7, ROOT.kCyan+2, ROOT.kBlack]
hist_list = []

canvas.cd()

for idx, era_key in enumerate(final_output.GetListOfKeys()):
    era_dir = final_output.Get(era_key.GetName())
    hist_key = era_dir.GetListOfKeys()[0]  # Assume first histogram (e.g. hPileup)
    hist = era_dir.Get(hist_key.GetName()).Clone()
    hist.SetDirectory(0)

    # Optional: Normalize histograms for shape comparison
    if hist.Integral() != 0:
        hist.Scale(1.0 / hist.Integral())

    hist.SetLineColor(colors[idx % len(colors)])
    hist.SetLineWidth(2)
    hist.SetTitle("Overlay of Pileup Distributions by Era")
    hist.GetXaxis().SetTitle("Pileup")
    hist.GetYaxis().SetTitle("Normalized Events")

    if idx == 0:
        hist.Draw("hist")
    else:
        hist.Draw("hist same")

    legend.AddEntry(hist, era_key.GetName(), "l")
    hist_list.append(hist)

legend.Draw()

for ext in ["png", "pdf"]:
    canvas.SaveAs(os.path.join(output_plot_dir, f"overlay_pileup_eras.{ext}"))

canvas.Close()
print(f"\nSaved overlay plot: {output_plot_dir}/overlay_pileup_eras.[png/pdf]")



