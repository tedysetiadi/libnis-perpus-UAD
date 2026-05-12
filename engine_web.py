#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
from itertools import combinations

import pandas as pd
import networkx as nx


# =========================================================
# BASIC UTILITIES
# =========================================================

def clean_text(x):
    if pd.isna(x):
        return ""
    s = str(x).replace("\n", " ").replace("\r", " ").strip()
    while "  " in s:
        s = s.replace("  ", " ")
    return s


def _norm_col(s):
    if s is None:
        return ""
    s = str(s).strip().lower()
    for ch in [".", ":", "-", "_", "/", "\\"]:
        s = s.replace(ch, " ")
    while "  " in s:
        s = s.replace("  ", " ")
    return s


def ensure_datetime(series):
    return pd.to_datetime(series, errors="coerce", dayfirst=True)


# =========================================================
# LANGUAGE HELPERS
# =========================================================

def get_labels(lang="id"):
    if lang == "en":
        return {
            "unknown": "Unknown",
            "returned": "Returned",
            "borrowed": "Borrowed",
            "member_group_unknown": "Unknown",
            "member_group_numeric": "Numeric ID",
            "member_group_other": "Other",
            "node_id": "Node ID",
            "name": "Name",
            "degree": "Degree Connectivity",
            "weighted_degree": "Weighted Connectivity",
            "betweenness": "Betweenness Role",
            "closeness": "Closeness Centrality",
            "priority_score": "Priority Score",
            "community": "Community",
            "node_count": "Number of Nodes",
            "sample_members": "Sample Members",
            "transaction_count": "Number of Circulation Transactions",
            "user_group": "User Group",
            "period": "Period",
            "collection_title": "Collection Title",
            "borrowing_frequency": "Borrowing Frequency",
            "member_id": "Member ID",
            "member_name": "Member Name",
            "academic_program": "Academic Program",
            "insight_top_collection": "The collection '{}' has the highest priority score and may be considered as a reference collection for acquisition reinforcement or collection development.",
            "insight_top_user": "The user '{}' shows relatively diverse borrowing behavior, indicating broader collection utilization patterns.",
            "insight_top_group": "The most active academic program is '{}' with {} circulation transactions. This information can support more targeted collection development.",
            "insight_peak_month": "The circulation peak occurred in {} with {} transactions.",
        }

    return {
        "unknown": "Tidak diketahui",
        "returned": "Kembali",
        "borrowed": "Dipinjam",
        "member_group_unknown": "Tidak diketahui",
        "member_group_numeric": "ID Numerik",
        "member_group_other": "Lainnya",
        "node_id": "KodeNode",
        "name": "Nama",
        "degree": "Jumlah Keterhubungan",
        "weighted_degree": "Intensitas Keterhubungan",
        "betweenness": "Peran Penghubung",
        "closeness": "Kedekatan Akses",
        "priority_score": "Skor Prioritas Koleksi",
        "community": "Community",
        "node_count": "JumlahNode",
        "sample_members": "ContohAnggota",
        "transaction_count": "Jumlah Transaksi Sirkulasi",
        "user_group": "Kelompok Pengguna",
        "period": "Periode",
        "collection_title": "Judul Koleksi",
        "borrowing_frequency": "Frekuensi Peminjaman",
        "member_id": "ID Anggota",
        "member_name": "Nama Anggota",
        "academic_program": "Program Studi",
        "insight_top_collection": "Koleksi '{}' memiliki skor prioritas tertinggi dan dapat dipertimbangkan sebagai koleksi acuan untuk pengembangan atau penambahan eksemplar.",
        "insight_top_user": "Anggota '{}' menunjukkan ragam bacaan yang relatif tinggi, sehingga dapat mencerminkan pola pemanfaatan koleksi yang lebih luas.",
        "insight_top_group": "Program studi paling aktif adalah '{}' dengan {} transaksi sirkulasi. Informasi ini dapat digunakan untuk pengembangan koleksi yang lebih tepat sasaran.",
        "insight_peak_month": "Puncak layanan sirkulasi terjadi pada periode {} dengan {} transaksi.",
    }


# =========================================================
# DATA LOADING AND PREPROCESSING
# =========================================================

def detect_header_row(raw0):
    for i in range(min(30, len(raw0))):
        vals = [_norm_col(x) for x in raw0.iloc[i].tolist()]
        row_text = " | ".join(vals)
        cond_title = ("judul" in row_text) or ("title" in row_text)
        cond_borrow = (
            "tgl pinjam" in row_text
            or "tanggal pinjam" in row_text
            or "borrow date" in row_text
            or "borrowing date" in row_text
        )
        cond_member = (
            "nim" in row_text
            or "nama" in row_text
            or "id anggota" in row_text
            or "member id" in row_text
            or "user id" in row_text
        )
        if cond_title and cond_borrow and cond_member:
            return i
    return 0


def infer_kelompok_anggota(member_id, lang="id"):
    labels = get_labels(lang)
    s = clean_text(member_id)
    if s == "":
        return labels["member_group_unknown"]
    s_up = s.upper()
    if s_up.startswith("MA"):
        return "MA"
    if s_up.startswith("MTS") or s_up.startswith("MTS."):
        return "MTs"
    if s.isdigit():
        return labels["member_group_numeric"]
    return labels["member_group_other"]


def load_data(file_path_or_buffer, lang="id"):
    labels = get_labels(lang)
    required_aliases = {
        "MemberID": ["ID Anggota", "Id Anggota", "No Anggota", "No. Anggota", "Nomor Anggota", "Member ID", "NIM", "User ID"],
        "MemberName": ["Nama Anggota", "Nama", "Nama Peminjam", "Peminjam", "Nama Member", "Member Name", "User Name"],
        "CopyCode": ["Kode Eksemplar", "Kode Buku", "Barcode", "No Inventaris", "No. Inventaris", "Inventory Number", "Copy Code", "Kode"],
        "InventoryNo": ["No Inventaris", "No. Inventaris", "Inventory Number"],
        "Title": ["Judul", "Judul Buku", "Nama Buku", "Title", "Collection Title"],
        "BorrowDate": ["Tanggal Pinjam", "Tgl Pinjam", "Tgl. Pinjam", "Borrow Date", "Borrowing Date", "Tanggal Peminjaman"],
        "DueDate": ["Tanggal Harus Kembali", "Tgl.Hrs. Kembali", "Tgl Hrs Kembali", "Due Date", "Return Due Date"],
        "ReturnDate": ["Tanggal Kembali", "Tgl Kembali", "Tgl. Kembali", "Return Date"],
        "Status": ["Status peminjaman", "Status", "Loan Status", "Return Status"],
        "Prodi": ["Prodi", "Program Studi", "Jurusan", "Program", "Academic Program", "Study Program"],
    }

    raw0 = pd.read_excel(file_path_or_buffer, header=None)
    header_row = detect_header_row(raw0)
    raw = pd.read_excel(file_path_or_buffer, header=header_row)
    raw = raw.dropna(axis=1, how="all")
    raw.columns = [clean_text(c) for c in raw.columns]
    norm_to_real = {_norm_col(c): c for c in raw.columns}

    def pick_col(canonical):
        for alias in required_aliases[canonical]:
            key = _norm_col(alias)
            if key in norm_to_real:
                return norm_to_real[key]
        return None

    chosen = {k: pick_col(k) for k in required_aliases}
    mandatory = ["MemberID", "MemberName", "CopyCode", "Title", "BorrowDate"]
    missing = [k for k in mandatory if chosen.get(k) is None]
    if missing:
        raise ValueError(f"Required columns were not found: {missing}. Detected columns: {list(raw.columns)}")

    use_cols = [v for v in chosen.values() if v is not None]
    df = raw[use_cols].copy()
    rename_map = {v: k for k, v in chosen.items() if v is not None}
    df.rename(columns=rename_map, inplace=True)

    for c in ["InventoryNo", "DueDate", "ReturnDate", "Status", "Prodi"]:
        if c not in df.columns:
            df[c] = None

    for c in ["MemberID", "MemberName", "CopyCode", "InventoryNo", "Title", "Status", "Prodi"]:
        df[c] = df[c].apply(clean_text)

    df["BorrowDate"] = ensure_datetime(df["BorrowDate"])
    df["DueDate"] = ensure_datetime(df["DueDate"])
    df["ReturnDate"] = ensure_datetime(df["ReturnDate"])

    df = df[(df["MemberID"] != "") & (df["Title"] != "")].copy()

    df["Status"] = df["Status"].replace({
        "0": labels["returned"],
        "1": labels["borrowed"],
        "Kembali": labels["returned"],
        "Dipinjam": labels["borrowed"],
        "Returned": labels["returned"],
        "Borrowed": labels["borrowed"],
    })
    df["Status"] = df["Status"].fillna("").replace("", labels["unknown"])
    df["Prodi"] = df["Prodi"].fillna("").replace("", labels["unknown"])
    df["KelompokAnggota"] = df["MemberID"].apply(lambda x: infer_kelompok_anggota(x, lang=lang))
    df["BorrowMonth"] = df["BorrowDate"].dt.to_period("M").astype(str)
    df["book_node"] = "B_" + df["Title"].str.lower().str.strip()
    df["member_node"] = "M_" + df["MemberID"].astype(str)
    return df


def filter_data(df, start_date=None, end_date=None, kelompok=None, prodi=None, status=None):
    out = df.copy()
    if start_date:
        out = out[out["BorrowDate"] >= pd.to_datetime(start_date)]
    if end_date:
        out = out[out["BorrowDate"] <= pd.to_datetime(end_date)]
    if kelompok and kelompok not in ["Semua", "All"]:
        out = out[out["KelompokAnggota"] == kelompok]
    if prodi and prodi not in ["Semua", "All"]:
        out = out[out["Prodi"] == prodi]
    if status and status not in ["Semua", "All"]:
        out = out[out["Status"] == status]
    return out


# =========================================================
# GRAPH CONSTRUCTION
# =========================================================

def build_book_graph(df):
    G = nx.Graph()
    for book_node, title in df[["book_node", "Title"]].drop_duplicates().itertuples(index=False):
        G.add_node(book_node, label=title, kind="Collection")
    grouped = df.groupby("member_node")["book_node"].apply(lambda x: list(dict.fromkeys(x)))
    for books in grouped:
        for a, b in combinations(books, 2):
            if G.has_edge(a, b):
                G[a][b]["weight"] += 1
            else:
                G.add_edge(a, b, weight=1)
    return G


def build_member_graph(df):
    G = nx.Graph()
    cols = ["member_node", "MemberID", "MemberName", "KelompokAnggota", "Prodi"]
    available_cols = [c for c in cols if c in df.columns]
    for row in df[available_cols].drop_duplicates().itertuples(index=False):
        row_dict = dict(zip(available_cols, row))
        G.add_node(
            row_dict.get("member_node"),
            label=row_dict.get("MemberName", ""),
            kind="User",
            member_id=row_dict.get("MemberID", ""),
            group=row_dict.get("KelompokAnggota", ""),
            academic_program=row_dict.get("Prodi", ""),
        )
    grouped = df.groupby("book_node")["member_node"].apply(lambda x: list(dict.fromkeys(x)))
    for members in grouped:
        for a, b in combinations(members, 2):
            if G.has_edge(a, b):
                G[a][b]["weight"] += 1
            else:
                G.add_edge(a, b, weight=1)
    return G


# =========================================================
# NETWORK METRICS
# =========================================================

def compute_metrics(G, lang="id"):
    labels = get_labels(lang)
    columns = [labels["node_id"], labels["name"], labels["degree"], labels["weighted_degree"], labels["betweenness"], labels["closeness"], labels["priority_score"]]
    if G.number_of_nodes() == 0:
        return pd.DataFrame(columns=columns)

    degree = dict(G.degree())
    weighted_degree = dict(G.degree(weight="weight"))
    betweenness = nx.betweenness_centrality(G, normalized=True, weight=None)
    closeness = nx.closeness_centrality(G)
    max_deg = max(degree.values()) if degree else 1
    max_bet = max(betweenness.values()) if betweenness else 1
    rows = []
    for node in G.nodes():
        deg = degree.get(node, 0)
        wdeg = weighted_degree.get(node, 0)
        bet = betweenness.get(node, 0.0)
        clo = closeness.get(node, 0.0)
        norm_deg = deg / max_deg if max_deg else 0
        norm_bet = bet / max_bet if max_bet else 0
        priority_score = norm_deg + norm_bet
        rows.append({
            labels["node_id"]: node,
            labels["name"]: G.nodes[node].get("label", node),
            labels["degree"]: int(deg),
            labels["weighted_degree"]: float(wdeg),
            labels["betweenness"]: float(bet),
            labels["closeness"]: float(clo),
            labels["priority_score"]: float(priority_score),
        })
    return pd.DataFrame(rows).sort_values([labels["priority_score"], labels["weighted_degree"]], ascending=False)


def detect_isolated(G):
    return [G.nodes[n].get("label", n) for n in G.nodes() if G.degree(n) == 0]


def detect_communities(G, lang="id"):
    labels = get_labels(lang)
    if G.number_of_nodes() == 0 or G.number_of_edges() == 0:
        return []
    communities = nx.community.greedy_modularity_communities(G, weight="weight")
    result = []
    for idx, comm in enumerate(communities, start=1):
        node_labels = [G.nodes[n].get("label", n) for n in comm]
        result.append({
            labels["community"]: idx,
            labels["node_count"]: len(comm),
            labels["sample_members"]: ", ".join(node_labels[:8]) + (" ..." if len(node_labels) > 8 else ""),
        })
    return result


# =========================================================
# DESCRIPTIVE TABLES
# =========================================================

def kelompok_stats(df, lang="id"):
    labels = get_labels(lang)
    out = df.groupby("KelompokAnggota").size().reset_index(name=labels["transaction_count"]).sort_values(labels["transaction_count"], ascending=False)
    out.rename(columns={"KelompokAnggota": labels["user_group"]}, inplace=True)
    return out


def prodi_stats(df, lang="id"):
    labels = get_labels(lang)
    out = df.groupby("Prodi").size().reset_index(name=labels["transaction_count"]).sort_values(labels["transaction_count"], ascending=False)
    out.rename(columns={"Prodi": labels["academic_program"]}, inplace=True)
    return out


def monthly_stats(df, lang="id"):
    labels = get_labels(lang)
    out = df.dropna(subset=["BorrowDate"]).groupby("BorrowMonth").size().reset_index(name=labels["transaction_count"]).sort_values("BorrowMonth")
    out.rename(columns={"BorrowMonth": labels["period"]}, inplace=True)
    return out


def top_titles(df, n=10, lang="id"):
    labels = get_labels(lang)
    out = df.groupby("Title").size().reset_index(name=labels["borrowing_frequency"]).sort_values(labels["borrowing_frequency"], ascending=False).head(n)
    out.rename(columns={"Title": labels["collection_title"]}, inplace=True)
    return out


def top_members(df, n=10, lang="id"):
    labels = get_labels(lang)
    group_col = "Prodi" if "Prodi" in df.columns else "KelompokAnggota"
    out = df.groupby(["MemberID", "MemberName", group_col]).size().reset_index(name=labels["borrowing_frequency"]).sort_values(labels["borrowing_frequency"], ascending=False).head(n)
    out.rename(columns={
        "MemberID": labels["member_id"],
        "MemberName": labels["member_name"],
        "KelompokAnggota": labels["user_group"],
        "Prodi": labels["academic_program"],
    }, inplace=True)
    return out


def circulation_summary(df):
    return {
        "total_transaksi": int(len(df)),
        "total_judul": int(df["Title"].nunique()),
        "total_anggota": int(df["MemberID"].nunique()),
    }


# =========================================================
# INSIGHTS
# =========================================================

def generate_library_insights(df, book_metrics, member_metrics, lang="id"):
    labels = get_labels(lang)
    insights = []
    name_col = labels["name"]
    transaction_col = labels["transaction_count"]

    if not book_metrics.empty and name_col in book_metrics.columns:
        top_book = book_metrics.iloc[0][name_col]
        insights.append(labels["insight_top_collection"].format(top_book))

    if not member_metrics.empty and name_col in member_metrics.columns:
        top_member = member_metrics.iloc[0][name_col]
        insights.append(labels["insight_top_user"].format(top_member))

    stats_df = prodi_stats(df, lang=lang) if "Prodi" in df.columns else kelompok_stats(df, lang=lang)
    group_label = labels["academic_program"] if "Prodi" in df.columns else labels["user_group"]
    if not stats_df.empty and group_label in stats_df.columns:
        top_group = stats_df.iloc[0][group_label]
        total = int(stats_df.iloc[0][transaction_col])
        insights.append(labels["insight_top_group"].format(top_group, total))

    mt = monthly_stats(df, lang=lang)
    if not mt.empty:
        peak = mt.sort_values(transaction_col, ascending=False).iloc[0]
        insights.append(labels["insight_peak_month"].format(peak[labels["period"]], int(peak[transaction_col])))

    return insights


# =========================================================
# EXPORT
# =========================================================

def export_excel(output_path, sheets):
    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        for name, df in sheets.items():
            df.to_excel(writer, sheet_name=str(name)[:31], index=False)


def export_gexf(G, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    nx.write_gexf(G, path)

