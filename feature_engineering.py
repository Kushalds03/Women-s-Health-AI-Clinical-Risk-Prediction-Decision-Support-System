import pandas as pd
import matplotlib.pyplot as plt
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score

# --- LOAD FINAL DATASET ---
df = pd.read_csv("project_data/processed/final_dataset_with_scores.csv")

# -------------------------------
# SELECT FEATURES FOR CLUSTERING
# -------------------------------
features = df[[
    "cycle_irregularity",
    "hormonal_stability_index",
    "pcos_risk_score",
    "thyroid_risk_score",
    "stress_impact",
    "fibroid_risk_score"
]]

# -------------------------------
# NORMALIZE DATA (IMPORTANT)
# -------------------------------
scaler = StandardScaler()
scaled_features = scaler.fit_transform(features)

# -------------------------------
# APPLY K-MEANS CLUSTERING
# -------------------------------
kmeans = KMeans(n_clusters=3, random_state=42)
df["cluster"] = kmeans.fit_predict(scaled_features)

# -------------------------------
# CLUSTERING QUALITY SCORE
# -------------------------------
sil_score = silhouette_score(scaled_features, df["cluster"])
print(f"\nSilhouette Score (higher is better): {round(float(sil_score), 4)}")

# -------------------------------
# MAP CLUSTERS TO MEANING
# -------------------------------
def label_cluster(c):
    if c == 0:
        return "Healthy"
    elif c == 1:
        return "Hormonal Imbalance"
    else:
        return "High Risk"

df["cluster_label"] = df["cluster"].apply(label_cluster)

# -------------------------------
# PCA 2D VISUALIZATION
# -------------------------------
pca = PCA(n_components=2, random_state=42)
pca_points = pca.fit_transform(scaled_features)
plt.figure(figsize=(8, 6))
scatter = plt.scatter(pca_points[:, 0], pca_points[:, 1], c=df["cluster"], cmap="viridis", alpha=0.75)
plt.title("Patient Clusters (PCA 2D Projection)")
plt.xlabel("PCA Component 1")
plt.ylabel("PCA Component 2")
plt.colorbar(scatter, label="Cluster ID")
plt.tight_layout()
plt.savefig("project_data/processed/cluster_pca_visualization.png", dpi=150)
plt.close()
print("Saved PCA visualization: project_data/processed/cluster_pca_visualization.png")

# -------------------------------
# SAVE MODEL OUTPUT
# -------------------------------
df.to_csv("project_data/processed/final_clustered_dataset.csv", index=False)

# -------------------------------
# SAMPLE OUTPUT
# -------------------------------
sample = df.iloc[0]

print("\n===============================")
print(" FINAL PATIENT ANALYSIS")
print("===============================\n")

print(f"Hormonal Stability Index: {round(sample['hormonal_stability_index'],2)}")
print(f"Cycle Irregularity: {round(sample['cycle_irregularity'],2)}%")

print("\nRisk Assessment:")
print(f"PCOS Risk: {sample['pcos_risk']}")
print(f"Thyroid Risk: {sample['thyroid_risk']}")
print(f"Stress Impact: {sample['stress_level']}")
print(f"Fibroid Risk: {sample['fibroid_risk']}")

print("\nCluster Group:", sample["cluster_label"])
print("Life Stage:", sample["life_stage"])