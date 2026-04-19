#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
from itertools import combinations

import pandas as pd
import networkx as nx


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
    return pd.to_datetime(series, errors="coerce")



def detect_header_row(raw0):
    for i in range(min(20, len(raw0))):
        vals = [_norm_col(x) for x in raw0.iloc[i].tolist()]
        row_text = " | ".join(vals)

        cond_title = "judul" in row_text
        cond_borrow = ("tgl pinjam" in row_text) or ("tanggal pinjam" in row_text)
        cond_member = ("nim" in row_text) or ("nama" in row_text) or ("id anggota" in row_text)

        if cond_title and cond_borrow and cond_member:
            return i
    return None

def load_data(file_path_or_buffer):
    required_aliases = {
        "MemberID": ["ID Anggota", "Id Anggota", "No Anggota", "No. Anggota", "Nomor Anggota", "Member ID", "NIM"],
        "MemberName": ["Nama Anggota", "Nama", "Nama Peminjam", "Peminjam", "Nama Member"],
        "CopyCode": ["Kode Eksemplar", "Kode Buku", "Barcode", "No Inventaris", "No. Inventaris", "Kode"],
        "InventoryNo": ["No Inventaris", "No. Inventaris"],
        "Title": ["Judul", "Judul Buku", "Nama Buku", "Title"],
        "BorrowDate": ["Tanggal Pinjam", "Tgl Pinjam", "Tgl. Pinjam", "Borrow Date", "Tanggal Peminjaman"],
        "DueDate": ["Tanggal Harus Kembali", "Tgl.Hrs. Kembali", "Tgl Hrs Kembali", "Jatuh Tempo"],
        "ReturnDate": ["Tanggal Kembali", "Tgl Kembali", "Tgl. Kembali", "Return Date"],
        "Status": ["Status peminjaman", "Status", "Loan Status"],
        "Prodi": ["Prodi", "Program Studi", "Jurusan", "Program"]
    }

    raw0 = pd.read_excel(file_path_or_buffer, header=None)
    header_row = detect_header_row(raw0)
    if header_row is None:
        raise ValueError(
            "Baris header tidak berhasil dikenali otomatis. "
            "Pastikan file memuat kolom seperti Judul, Tgl. Pinjam, NIM, dan Nama."
        )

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
    missing = [k for k, v in chosen.items() if v is None and k in ["MemberID", "MemberName", "CopyCode", "Title", "BorrowDate", "Prodi"]]
    if missing:
        raise ValueError(f"Kolom wajib tidak ditemukan: {missing}. Kolom terbaca: {list(raw.columns)}")

    use_cols = [v for v in chosen.values() if v is not None]
    df = raw[use_cols].copy()
    rename_map = {v: k for k, v in chosen.items() if v is not None}
    df.rename(columns=rename_map, inplace=True)

    for c in ["InventoryNo", "DueDate", "ReturnDate", "Status"]:
        if c not in df.columns:
            df[c] = None

    for c in ["MemberID", "MemberName", "CopyCode", "InventoryNo", "Title", "Status", "Prodi"]:
        df[c] = df[c].apply(clean_text)

    df["BorrowDate"] = ensure_datetime(df["BorrowDate"])
    df["DueDate"] = ensure_datetime(df["DueDate"])
    df["ReturnDate"] = ensure_datetime(df["ReturnDate"])

    df = df[(df["MemberID"] != "") & (df["Title"] != "")].copy()
    df["Status"] = df["Status"].replace({"0": "Kembali", "1": "Dipinjam"})
    df["Status"] = df["Status"].fillna("").replace("", "Tidak diketahui")
    df["Prodi"] = df["Prodi"].fillna("").replace("", "Tidak diketahui")
    df["BorrowMonth"] = df["BorrowDate"].dt.to_period("M").astype(str)

    # gunakan judul sebagai node konseptual, barcode/inventaris sebagai atribut
    df["book_node"] = "B_" + df["Title"].str.lower().str.strip()
    df["member_node"] = "M_" + df["MemberID"].astype(str)

    return df


def filter_data(df, start_date=None, end_date=None, prodi=None, status=None):
    out = df.copy()
    if start_date:
        out = out[out["BorrowDate"] >= pd.to_datetime(start_date)]
    if end_date:
        out = out[out["BorrowDate"] <= pd.to_datetime(end_date)]
    if prodi and prodi != "Semua":
        out = out[out["Prodi"] == prodi]
    if status and status != "Semua":
        out = out[out["Status"] == status]
    return out


def build_book_graph(df):
    G = nx.Graph()
    for _, row in df[["book_node", "Title", "Prodi"]].drop_duplicates().iterrows():
        G.add_node(row["book_node"], label=row["Title"], kind="Buku")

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
    cols = ["member_node", "MemberID", "MemberName", "Prodi"]
    for _, row in df[cols].drop_duplicates().iterrows():
        G.add_node(
            row["member_node"],
            label=row["MemberName"],
            kind="Peminjam",
            member_id=row["MemberID"],
            prodi=row["Prodi"]
        )

    grouped = df.groupby("book_node")["member_node"].apply(lambda x: list(dict.fromkeys(x)))
    for members in grouped:
        for a, b in combinations(members, 2):
            if G.has_edge(a, b):
                G[a][b]["weight"] += 1
            else:
                G.add_edge(a, b, weight=1)
    return G


def compute_metrics(G, node_kind="Node"):
    if G.number_of_nodes() == 0:
        return pd.DataFrame(columns=[
            "KodeNode", "Nama", "Jumlah Keterhubungan", "Intensitas Keterhubungan",
            "Peran Penghubung", "Kedekatan Akses", "Skor Prioritas"
        ])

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
        skor = (deg / max_deg if max_deg else 0) + (bet / max_bet if max_bet else 0)

        rows.append({
            "KodeNode": node,
            "Nama": G.nodes[node].get("label", node),
            "Jumlah Keterhubungan": int(deg),
            "Intensitas Keterhubungan": float(wdeg),
            "Peran Penghubung": float(bet),
            "Kedekatan Akses": float(clo),
            "Skor Prioritas": float(skor),
        })

    return pd.DataFrame(rows).sort_values(
        ["Skor Prioritas", "Intensitas Keterhubungan"],
        ascending=False
    )


def detect_communities(G):
    if G.number_of_nodes() == 0 or G.number_of_edges() == 0:
        return []

    communities = nx.community.greedy_modularity_communities(G, weight="weight")
    result = []
    for idx, comm in enumerate(communities, start=1):
        labels = [G.nodes[n].get("label", n) for n in comm]
        result.append({
            "Community": idx,
            "JumlahNode": len(comm),
            "ContohAnggota": ", ".join(labels[:8]) + (" ..." if len(labels) > 8 else "")
        })
    return result


def prodi_stats(df):
    out = (
        df.groupby("Prodi")
        .size()
        .reset_index(name="Jumlah Transaksi Sirkulasi")
        .sort_values("Jumlah Transaksi Sirkulasi", ascending=False)
    )
    out.rename(columns={"Prodi": "Program Studi"}, inplace=True)
    return out


def monthly_stats(df):
    out = (
        df.dropna(subset=["BorrowDate"])
        .groupby("BorrowMonth")
        .size()
        .reset_index(name="Jumlah Transaksi Sirkulasi")
        .sort_values("BorrowMonth")
    )
    out.rename(columns={"BorrowMonth": "Periode"}, inplace=True)
    return out


def top_titles(df, n=10):
    out = (
        df.groupby("Title")
        .size()
        .reset_index(name="Frekuensi Peminjaman")
        .sort_values("Frekuensi Peminjaman", ascending=False)
        .head(n)
    )
    out.rename(columns={"Title": "Judul Koleksi"}, inplace=True)
    return out


def top_members(df, n=10):
    out = (
        df.groupby(["MemberID", "MemberName", "Prodi"])
        .size()
        .reset_index(name="Frekuensi Peminjaman")
        .sort_values("Frekuensi Peminjaman", ascending=False)
        .head(n)
    )
    out.rename(columns={
        "MemberID": "NIM",
        "MemberName": "Nama Pemustaka",
        "Prodi": "Program Studi"
    }, inplace=True)
    return out


def circulation_summary(df):
    return {
        "total_transaksi": int(len(df)),
        "total_judul": int(df["Title"].nunique()),
        "total_anggota": int(df["MemberID"].nunique()),
    }


def generate_library_insights(df, book_metrics, member_metrics):
    insights = []

    if not book_metrics.empty:
        top_book = book_metrics.iloc[0]["Nama"]
        insights.append(
            f"Koleksi '{top_book}' memiliki skor prioritas tertinggi dan dapat dipertimbangkan sebagai koleksi acuan untuk penambahan eksemplar atau penguatan layanan."
        )

    if not member_metrics.empty:
        top_member = member_metrics.iloc[0]["Nama"]
        insights.append(
            f"Pemustaka '{top_member}' menunjukkan ragam bacaan yang relatif tinggi, sehingga dapat mencerminkan pola pemanfaatan koleksi yang lebih luas."
        )

    ps = prodi_stats(df)
    if not ps.empty:
        top_prog = ps.iloc[0]["Program Studi"]
        total = int(ps.iloc[0]["Jumlah Transaksi Sirkulasi"])
        insights.append(
            f"Program studi paling aktif adalah '{top_prog}' dengan {total} transaksi sirkulasi. Informasi ini dapat digunakan untuk menyelaraskan pengembangan koleksi dengan kebutuhan akademik prodi."
        )

    mt = monthly_stats(df)
    if not mt.empty:
        peak = mt.sort_values("Jumlah Transaksi Sirkulasi", ascending=False).iloc[0]
        insights.append(
            f"Puncak sirkulasi terjadi pada periode {peak['Periode']} dengan {int(peak['Jumlah Transaksi Sirkulasi'])} transaksi."
        )

    return insights


def export_excel(output_path, sheets):
    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        for name, df in sheets.items():
            df.to_excel(writer, sheet_name=name[:31], index=False)


def export_gexf(G, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    nx.write_gexf(G, path)
