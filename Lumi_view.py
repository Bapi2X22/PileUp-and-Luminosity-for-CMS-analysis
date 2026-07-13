import pandas as pd
import matplotlib.pyplot as plt

# Load the CSV and apply preprocessing
columns = [
    "run:fill", "ls", "time", "beamstatus", "E(GeV)",
    "delivered(/fb)", "recorded(/fb)", "avgpu", "source"
]
df = pd.read_csv("lumi_byls.csv", comment="#", header=None, names=columns)

# Filter valid datetimes
df = df[df['time'].astype(str).str.contains(r'\d{2}/\d{2}/\d{2} \d{2}:\d{2}:\d{2}', na=False)]
df['time'] = pd.to_datetime(df['time'], format="%m/%d/%y %H:%M:%S", errors='coerce')
df = df.dropna(subset=['time'])
df = df.sort_values('time')

# Convert delivered and recorded to numeric
df['delivered(/fb)'] = pd.to_numeric(df['delivered(/fb)'], errors='coerce')
df['recorded(/fb)'] = pd.to_numeric(df['recorded(/fb)'], errors='coerce')
df = df.dropna(subset=['delivered(/fb)', 'recorded(/fb)'])

# Cumulative sums
df['cumulative_delivered'] = df['delivered(/fb)'].cumsum()
df['cumulative_recorded'] = df['recorded(/fb)'].cumsum()

# Final values
final_time = df['time'].iloc[-1]
final_delivered = df['cumulative_delivered'].iloc[-1]
final_recorded = df['cumulative_recorded'].iloc[-1]
middle_time = df['time'].iloc[len(df) // 2]

# Plotting
plt.figure(figsize=(12, 6))

# # Step plots
# plt.step(df['time'], df['cumulative_delivered'], where='post', label='Delivered', color='royalblue')
# plt.step(df['time'], df['cumulative_recorded'], where='post', label='Recorded', color='goldenrod')

# Step plots with values in the legend labels
plt.step(df['time'], df['cumulative_delivered'], where='post',
         label=f'Delivered ({final_delivered:.2f} fb$^{{-1}}$)', color='royalblue')

plt.step(df['time'], df['cumulative_recorded'], where='post',
         label=f'Recorded ({final_recorded:.2f} fb$^{{-1}}$)', color='goldenrod')

# Fill area under both curves
plt.fill_between(df['time'], 0, df['cumulative_delivered'], step='post', color='royalblue', alpha=0.4)
plt.fill_between(df['time'], 0, df['cumulative_recorded'], step='post', color='goldenrod', alpha=0.4)

# Labels and grid
plt.xlabel("Date (UTC)")
plt.ylabel("Integrated Luminosity (fb$^{-1}$)")
plt.title("CMS Delivered vs Recorded Luminosity (2022)")
plt.grid(True, linestyle='--', linewidth=0.5)
plt.legend()
plt.xticks(rotation=45)
plt.tight_layout()

# Save and show
output_path = "time_vs_Lumi_2022.png"
plt.savefig(output_path)

