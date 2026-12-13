import os
import warnings
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.cluster import KMeans, AgglomerativeClustering
from sklearn.metrics import silhouette_score, adjusted_rand_score
from sklearn.decomposition import PCA
from scipy.cluster.hierarchy import dendrogram, linkage

warnings.filterwarnings("ignore")
sns.set_theme(style="whitegrid", font_scale=1.05)

DATA_PATH = os.path.join("data", "jobs_clean.csv")
OUT_DIR = "outputs"
os.makedirs(OUT_DIR, exist_ok=True)


def run_eda(df):
    """1. التحليل الاستكشافي وحفظ الرسوم البيانية الأساسية"""
    fig, axes = plt.subplots(1, 2, figsize=(15, 5.5))

    # توزيع المدن (أعلى 10)
    top_cities = df["city_standardized"].value_counts().head(10)
    sns.barplot(x=top_cities.values, y=top_cities.index, palette="viridis", ax=axes[0])
    axes[0].set_title("Top 10 Standardized Locations in Job Postings", fontweight="bold")
    axes[0].set_xlabel("Number of Postings")
    axes[0].set_ylabel("")
    for i, v in enumerate(top_cities.values):
        axes[0].text(v + 2, i, str(v), va="center", fontsize=9.5)

    # توزيع القطاعات والمصادر
    ct_source = pd.crosstab(df["source"], df["sector_clean"])
    ct_source.plot(kind="bar", stacked=True, color=["#2b5c8f", "#e07a5f"], ax=axes[1], rot=0)
    axes[1].set_title("Job Postings by Portal Source & Sector", fontweight="bold")
    axes[1].set_xlabel("Source Portal")
    axes[1].set_ylabel("Number of Postings")
    axes[1].legend(title="Sector")

    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "01_eda_distributions.png"), dpi=300)
    plt.close()

    # الرسم الثاني: المؤهل العلمي والخبرة حسب المصدر
    fig, axes = plt.subplots(1, 2, figsize=(15, 5.5))

    deg_order = ["Unspecified", "High School", "Diploma", "Bachelor", "Master", "Doctorate"]
    df_deg = df.copy()
    df_deg["degree_plot"] = df_deg["degree_standardized"].replace({"Other / Unspecified": "Unspecified"})
    sns.countplot(data=df_deg, x="degree_plot", hue="source", order=deg_order, palette="Set2", ax=axes[0])
    axes[0].set_title("Required Education Level by Source", fontweight="bold")
    axes[0].set_xlabel("Education Level")
    axes[0].set_ylabel("Count")
    axes[0].tick_params(axis="x", rotation=20)

    sns.boxplot(data=df, x="source", y="experience_years_imputed", palette="Set2", ax=axes[1])
    axes[1].set_title("Required Experience Distribution (Imputed Years)", fontweight="bold")
    axes[1].set_xlabel("Source Portal")
    axes[1].set_ylabel("Minimum Years of Experience")

    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "02_eda_education_experience.png"), dpi=300)
    plt.close()
    print("[EDA] Saved 01_eda_distributions.png and 02_eda_education_experience.png")


def build_feature_matrix(df):
    """2. تجهيز مصفوفة الميزات الموحدة للتجميع"""
    num_cols = [
        "degree_level_num",
        "experience_years_imputed",
        "experience_is_missing",
        "title_word_count",
        "desc_char_length",
        "has_english_in_title",
        "has_arabic_in_title",
    ]
    cat_cols = ["city_standardized", "sector_clean", "contract_type_clean"]

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), num_cols),
            ("cat", OneHotEncoder(sparse_output=False, handle_unknown="ignore"), cat_cols),
        ]
    )
    X = preprocessor.fit_transform(df)
    feature_names = num_cols + list(preprocessor.named_transformers_["cat"].get_feature_names_out(cat_cols))
    return X, feature_names


def evaluate_k_range(X, k_range=range(2, 9)):
    """3. حساب Inertia و Silhouette Score لاختيار العدد الأمثل للمجموعات"""
    inertias, silhouettes = [], []
    for k in k_range:
        km = KMeans(n_clusters=k, random_state=42, n_init=20)
        labels = km.fit_predict(X)
        inertias.append(km.inertia_)
        silhouettes.append(silhouette_score(X, labels))

    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    axes[0].plot(list(k_range), inertias, marker="o", linewidth=2, color="#1d3557")
    axes[0].set_title("Elbow Method (K-Means Inertia)", fontweight="bold")
    axes[0].set_xlabel("Number of Clusters (k)")
    axes[0].set_ylabel("Inertia (Within-Cluster SSE)")

    axes[1].plot(list(k_range), silhouettes, marker="s", linewidth=2, color="#e63946")
    axes[1].set_title("Silhouette Score Across Cluster Counts", fontweight="bold")
    axes[1].set_xlabel("Number of Clusters (k)")
    axes[1].set_ylabel("Mean Silhouette Coefficient")
    for k, s in zip(k_range, silhouettes):
        axes[1].annotate(f"{s:.3f}", (k, s), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=9)

    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "03_optimal_k_evaluation.png"), dpi=300)
    plt.close()

    metrics_df = pd.DataFrame({"k": list(k_range), "inertia": inertias, "silhouette": silhouettes})
    metrics_df.to_csv(os.path.join(OUT_DIR, "k_selection_metrics.csv"), index=False)
    print("\n[Model Selection Metrics]")
    print(metrics_df.to_string(index=False))
    return metrics_df


def run_clustering_and_profiling(df, X, optimal_k=4):
    """4. تطبيق K-Means و Hierarchical Clustering وتوليد ملفات التفسير والـ PCA"""
    # K-Means
    km = KMeans(n_clusters=optimal_k, random_state=42, n_init=30)
    df["cluster_kmeans"] = km.fit_predict(X)
    sil_km = silhouette_score(X, df["cluster_kmeans"])

    # Agglomerative Hierarchical Clustering (Ward)
    agg = AgglomerativeClustering(n_clusters=optimal_k, linkage="ward")
    df["cluster_hierarchical"] = agg.fit_predict(X)
    sil_agg = silhouette_score(X, df["cluster_hierarchical"])
    ari = adjusted_rand_score(df["cluster_kmeans"], df["cluster_hierarchical"])

    print(f"\n[Clustering Results (k={optimal_k})]")
    print(f"K-Means Silhouette Score      : {sil_km:.4f}")
    print(f"Hierarchical Silhouette Score : {sil_agg:.4f}")
    print(f"K-Means vs Hierarchical ARI   : {ari:.4f}")

    # رسم Dendrogram
    plt.figure(figsize=(13, 5.5))
    Z = linkage(X, method="ward")
    dendrogram(Z, truncate_mode="lastp", p=30, leaf_rotation=90, leaf_font_size=9, show_contracted=True)
    plt.title("Hierarchical Clustering Dendrogram (Ward Linkage, Truncated to 30 Leaves)", fontweight="bold")
    plt.xlabel("Cluster Size / Sample Index")
    plt.ylabel("Euclidean Distance (Ward)")
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "04_hierarchical_dendrogram.png"), dpi=300)
    plt.close()

    # إسقاط PCA ثنائي الأبعاد
    pca = PCA(n_components=2, random_state=42)
    coords = pca.fit_transform(X)
    df["pca_1"] = coords[:, 0]
    df["pca_2"] = coords[:, 1]
    var_exp = pca.explained_variance_ratio_ * 100

    plt.figure(figsize=(10, 6.5))
    sns.scatterplot(
        data=df, x="pca_1", y="pca_2", hue="cluster_kmeans", style="source",
        palette="tab10", s=75, alpha=0.85
    )
    plt.title(
        f"2D PCA Projection of Palestinian Job Postings (K-Means, k={optimal_k})\n"
        f"Explained Variance: PC1 = {var_exp[0]:.1f}%, PC2 = {var_exp[1]:.1f}%",
        fontweight="bold"
    )
    plt.xlabel(f"Principal Component 1 ({var_exp[0]:.1f}%)")
    plt.ylabel(f"Principal Component 2 ({var_exp[1]:.1f}%)")
    plt.legend(title="Cluster / Portal", bbox_to_anchor=(1.02, 1), loc="upper left")
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "05_pca_clusters.png"), dpi=300)
    plt.close()

    # استخراج ملخص خصائص كل مجموعة (Cluster Profiling)
    profile = df.groupby("cluster_kmeans").agg(
        count=("job_id", "count"),
        pct_total=("job_id", lambda s: round(len(s) / len(df) * 100, 1)),
        pct_jobs_ps=("source", lambda s: round((s == "jobs.ps").mean() * 100, 1)),
        pct_ngo=("sector_clean", lambda s: round((s == "NGO / Non-Profit").mean() * 100, 1)),
        mean_degree_num=("degree_level_num", lambda s: round(s.mean(), 2)),
        top_degree=("degree_standardized", lambda s: s.mode()[0]),
        mean_exp_years=("experience_years_imputed", lambda s: round(s.mean(), 2)),
        mean_title_words=("title_word_count", lambda s: round(s.mean(), 1)),
        mean_desc_chars=("desc_char_length", lambda s: round(s.mean(), 1)),
        pct_english_title=("has_english_in_title", lambda s: round(s.mean() * 100, 1)),
        pct_arabic_title=("has_arabic_in_title", lambda s: round(s.mean() * 100, 1)),
        top_city=("city_standardized", lambda s: s.mode()[0]),
        top_contract=("contract_type_clean", lambda s: s.mode()[0]),
    ).reset_index()

    profile.to_csv(os.path.join(OUT_DIR, "cluster_profiles.csv"), index=False, encoding="utf-8-sig")
    df.to_csv(os.path.join(OUT_DIR, "jobs_clustered.csv"), index=False, encoding="utf-8-sig")

    print("\n[Cluster Profiles Summary]")
    print(profile.to_string(index=False))

    print("\n[Sample Job Titles per Cluster]")
    for cid in sorted(df["cluster_kmeans"].unique()):
        samples = df[df["cluster_kmeans"] == cid]["title_clean"].head(5).tolist()
        print(f"Cluster {cid}: {samples}")


if __name__ == "__main__":
    df = pd.read_csv(DATA_PATH)
    run_eda(df)
    X, _ = build_feature_matrix(df)
    evaluate_k_range(X, k_range=range(2, 9))
    run_clustering_and_profiling(df, X, optimal_k=4)