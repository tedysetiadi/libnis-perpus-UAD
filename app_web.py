#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# -*- coding: utf-8 -*-

import os
import uuid

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import networkx as nx
from flask import Flask, render_template, request, send_file, redirect, url_for
from werkzeug.utils import secure_filename

import engine_web as engine

app = Flask(__name__)

# =========================================================
# LANGUAGE CONFIGURATION
# =========================================================

LANG = {
    "id": {
        "library_name": "Perpustakaan Universitas Ahmad Dahlan",
        "dashboard_title": "Dashboard Layanan dan Pengembangan Koleksi Perpustakaan",
        "system_functions": "Fungsi Sistem",
        "summary": "Ringkasan sirkulasi",
        "collection_map": "Peta keterkaitan koleksi",
        "user_similarity": "Peta kesamaan minat baca pemustaka",
        "reading_communities": "Kelompok minat baca",
        "collection_reports": "Laporan pengembangan koleksi",
        "library_benefits": "Manfaat bagi Perpustakaan",
        "benefit_1": "Membantu evaluasi koleksi",
        "benefit_2": "Membaca kecenderungan minat baca",
        "benefit_3": "Menentukan prioritas pengadaan",
        "benefit_4": "Mendukung layanan berbasis data",
        "benefit_5": "Menyediakan laporan pengambilan keputusan",
        "system_description": "Sistem Analisis Layanan dan Koleksi Perpustakaan",
        "upload_section": "Unggah Data Sirkulasi dan Atur Penyaringan",
        "upload_file": "File Excel Data Sirkulasi",
        "start_period": "Periode Awal",
        "end_period": "Periode Akhir",
        "study_program": "Program Studi",
        "all": "Semua",
        "show_analysis": "Tampilkan Analisis",
        "summary_title": "Ringkasan Statistik Layanan",
        "total_transactions": "Jumlah transaksi sirkulasi",
        "total_titles": "Jumlah judul koleksi terpinjam",
        "total_users": "Jumlah pemustaka",
        "download_title": "Unduh Hasil Analisis dan Laporan",
        "download_excel": "Unduh Laporan Excel",
        "download_books": "Unduh Data Visualisasi Koleksi",
        "download_users": "Unduh Data Visualisasi Pemustaka",
        "graph_section": "Visualisasi Keterkaitan Koleksi dan Minat Baca",
        "graph_books": "Peta Keterkaitan Koleksi",
        "graph_users": "Peta Kesamaan Minat Baca Pemustaka",
        "priority_collections": "Koleksi Prioritas untuk Pengembangan",
        "active_users": "Pemustaka dengan Ragam Bacaan Tinggi",
        "active_programs": "Program Studi Paling Aktif",
        "monthly_trends": "Tren Sirkulasi Bulanan",
        "top_titles": "Judul dengan Frekuensi Peminjaman Tertinggi",
        "top_members": "Pemustaka Paling Aktif Meminjam",
        "communities": "Kelompok Minat Baca Berdasarkan Pola Peminjaman",
        "community_label": "Kelompok Minat Baca",
        "insights": "Catatan Ringkas untuk Pustakawan",
        "success": "Analisis sirkulasi berhasil ditampilkan.",
        "upload_error": "Silakan unggah file Excel terlebih dahulu.",
        "processing_error": "Data tidak dapat diproses",
        "empty_raw": "File berhasil dibaca, tetapi tidak ditemukan data sirkulasi yang valid. Periksa nama kolom dan isi data.",
        "empty_filtered": "Data berhasil dibaca, tetapi hasil penyaringan kosong. Silakan kosongkan filter atau pilih program studi/periode yang sesuai.",
        "no_visualization": "Data visualisasi belum tersedia",
        "no_community": "Belum terbentuk kelompok minat baca dari data yang dianalisis.",
        "no_insight": "Catatan analisis belum tersedia.",
        "sheet_filtered": "DataSirkulasiTersaring",
        "sheet_priority": "KoleksiPrioritas",
        "sheet_users": "PemustakaAktif",
        "sheet_program": "ProdiAktif",
        "sheet_monthly": "TrenSirkulasiBulanan",
        "sheet_titles": "JudulSeringDipinjam",
        "sheet_top_users": "PemustakaPalingAktif",
    },
    "en": {
        "library_name": "Universitas Ahmad Dahlan Library",
        "dashboard_title": "Library Service and Collection Development Dashboard",
        "system_functions": "System Functions",
        "summary": "Circulation summary",
        "collection_map": "Collection relationship network",
        "user_similarity": "User borrowing similarity network",
        "reading_communities": "Reading communities",
        "collection_reports": "Collection development reports",
        "library_benefits": "Benefits for Libraries",
        "benefit_1": "Supports collection evaluation",
        "benefit_2": "Identifies borrowing trends",
        "benefit_3": "Determines acquisition priorities",
        "benefit_4": "Supports data-driven services",
        "benefit_5": "Provides decision-support reports",
        "system_description": "Library Service and Collection Analytics System",
        "upload_section": "Upload Circulation Data and Configure Filters",
        "upload_file": "Circulation Excel File",
        "start_period": "Start Period",
        "end_period": "End Period",
        "study_program": "Academic Program",
        "all": "All",
        "show_analysis": "Show Analysis",
        "summary_title": "Service Statistics Summary",
        "total_transactions": "Total circulation transactions",
        "total_titles": "Total borrowed collection titles",
        "total_users": "Total users",
        "download_title": "Download Analysis Results and Reports",
        "download_excel": "Download Excel Report",
        "download_books": "Download Collection Visualization",
        "download_users": "Download User Visualization",
        "graph_section": "Collection and Borrowing Relationship Visualization",
        "graph_books": "Collection Relationship Network",
        "graph_users": "User Borrowing Similarity Network",
        "priority_collections": "Priority Collections for Development",
        "active_users": "Users with High Reading Diversity",
        "active_programs": "Most Active Academic Programs",
        "monthly_trends": "Monthly Circulation Trends",
        "top_titles": "Most Frequently Borrowed Titles",
        "top_members": "Most Active Borrowers",
        "communities": "Reading Communities Based on Borrowing Patterns",
        "community_label": "Reading Community",
        "insights": "Analytical Notes for Librarians",
        "success": "Library circulation analysis completed successfully.",
        "upload_error": "Please upload the circulation Excel file first.",
        "processing_error": "Unable to process the uploaded data",
        "empty_raw": "The file was read, but no valid circulation records were found. Please check column names and data content.",
        "empty_filtered": "The data was read successfully, but the selected filters returned no records. Please reset filters or select a suitable academic program/period.",
        "no_visualization": "No visualization data available",
        "no_community": "No reading community was detected from the analyzed data.",
        "no_insight": "No analytical notes are available.",
        "sheet_filtered": "FilteredCirculationData",
        "sheet_priority": "PriorityCollections",
        "sheet_users": "ActiveUsers",
        "sheet_program": "ActiveAcademicPrograms",
        "sheet_monthly": "MonthlyCirculationTrends",
        "sheet_titles": "MostBorrowedTitles",
        "sheet_top_users": "MostActiveUsers",
    },
}

UPLOAD_FOLDER = "uploads"
OUTPUT_FOLDER = "output"
GRAPH_FOLDER = os.path.join("static", "graphs")

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)
os.makedirs(GRAPH_FOLDER, exist_ok=True)


def _get_lang_from_request():
    lang = request.form.get("lang") or request.args.get("lang") or "en"
    return lang if lang in LANG else "en"


def _get_program_options(df_raw):
    if df_raw is None or df_raw.empty or "Prodi" not in df_raw.columns:
        return []
    return sorted(x for x in df_raw["Prodi"].dropna().astype(str).unique().tolist() if x.strip())


def draw_graph_to_file(G, filepath, title, no_data_text="No visualization data available", max_nodes=70, max_labels=30):
    if G.number_of_nodes() == 0:
        fig = plt.figure(figsize=(8, 6))
        plt.text(0.5, 0.5, no_data_text, ha="center", va="center", fontsize=16)
        plt.title(title)
        plt.axis("off")
        plt.savefig(filepath, bbox_inches="tight")
        plt.close(fig)
        return

    if G.number_of_nodes() > max_nodes:
        weighted_degree = dict(G.degree(weight="weight"))
        keep = sorted(weighted_degree, key=weighted_degree.get, reverse=True)[:max_nodes]
        G_plot = G.subgraph(keep).copy()
    else:
        G_plot = G.copy()

    fig = plt.figure(figsize=(9, 7))
    pos = nx.spring_layout(G_plot, seed=42, k=0.7)
    weights = [G_plot[u][v].get("weight", 1) for u, v in G_plot.edges()]
    widths = [0.4 + min(w, 5) * 0.35 for w in weights]

    nx.draw_networkx_nodes(G_plot, pos, node_size=90, alpha=0.85)
    nx.draw_networkx_edges(G_plot, pos, width=widths, alpha=0.25)

    if G_plot.number_of_nodes() <= max_labels:
        labels = {n: G_plot.nodes[n].get("label", n) for n in G_plot.nodes()}
        nx.draw_networkx_labels(G_plot, pos, labels=labels, font_size=7)

    plt.title(f"{title}\nNodes={G_plot.number_of_nodes()} | Edges={G_plot.number_of_edges()}")
    plt.axis("off")
    plt.savefig(filepath, bbox_inches="tight")
    plt.close(fig)


@app.route("/", methods=["GET", "POST"])
def index():
    lang = _get_lang_from_request()
    T = LANG[lang]

    if request.method == "POST":
        file = request.files.get("file")
        if not file or file.filename == "":
            return render_template("index.html", error=T["upload_error"], T=T, lang=lang, all_prodi=[])

        filename = secure_filename(file.filename)
        unique_id = str(uuid.uuid4())[:8]
        saved_path = os.path.join(UPLOAD_FOLDER, f"{unique_id}_{filename}")
        file.save(saved_path)

        try:
            df_raw = engine.load_data(saved_path, lang=lang)
            all_prodi = _get_program_options(df_raw)

            if df_raw.empty:
                return render_template("index.html", error=T["empty_raw"], T=T, lang=lang, all_prodi=all_prodi)

            start_date = request.form.get("start_date") or None
            end_date = request.form.get("end_date") or None
            prodi = request.form.get("prodi") or None
            status = request.form.get("status") or None

            df = engine.filter_data(df_raw, start_date=start_date, end_date=end_date, prodi=prodi, status=status)

            if df.empty:
                return render_template("index.html", error=T["empty_filtered"], T=T, lang=lang, all_prodi=all_prodi)

            summary = engine.circulation_summary(df)
            G_books = engine.build_book_graph(df)
            G_members = engine.build_member_graph(df)

            m_books = engine.compute_metrics(G_books, lang=lang)
            m_members = engine.compute_metrics(G_members, lang=lang)
            prodi_df = engine.prodi_stats(df, lang=lang)
            monthly_df = engine.monthly_stats(df, lang=lang)
            top_titles_df = engine.top_titles(df, 10, lang=lang)
            top_members_df = engine.top_members(df, 10, lang=lang)
            communities = engine.detect_communities(G_books, lang=lang)
            insights = engine.generate_library_insights(df, m_books, m_members, lang=lang)

            book_graph_file = f"book_graph_{unique_id}.png"
            member_graph_file = f"member_graph_{unique_id}.png"
            draw_graph_to_file(G_books, os.path.join(GRAPH_FOLDER, book_graph_file), T["graph_books"], T["no_visualization"])
            draw_graph_to_file(G_members, os.path.join(GRAPH_FOLDER, member_graph_file), T["graph_users"], T["no_visualization"])

            excel_path = os.path.join(OUTPUT_FOLDER, f"libnis_report_{unique_id}.xlsx")
            engine.export_excel(excel_path, {
                T["sheet_filtered"]: df,
                T["sheet_priority"]: m_books,
                T["sheet_users"]: m_members,
                T["sheet_program"]: prodi_df,
                T["sheet_monthly"]: monthly_df,
                T["sheet_titles"]: top_titles_df,
                T["sheet_top_users"]: top_members_df,
            })

            gexf_books = os.path.join(OUTPUT_FOLDER, f"collection_network_{unique_id}.gexf")
            gexf_members = os.path.join(OUTPUT_FOLDER, f"user_network_{unique_id}.gexf")
            engine.export_gexf(G_books, gexf_books)
            engine.export_gexf(G_members, gexf_members)

            return render_template(
                "index.html",
                T=T,
                lang=lang,
                success=T["success"],
                summary=summary,
                insights=insights,
                book_table=m_books.head(15).to_html(classes="table table-striped", index=False),
                member_table=m_members.head(15).to_html(classes="table table-striped", index=False),
                prodi_table=prodi_df.to_html(classes="table table-striped", index=False),
                monthly_table=monthly_df.to_html(classes="table table-striped", index=False),
                top_titles_table=top_titles_df.to_html(classes="table table-striped", index=False),
                top_members_table=top_members_df.to_html(classes="table table-striped", index=False),
                communities=communities,
                book_graph=book_graph_file,
                member_graph=member_graph_file,
                excel_file=os.path.basename(excel_path),
                gexf_books=os.path.basename(gexf_books),
                gexf_members=os.path.basename(gexf_members),
                all_prodi=all_prodi,
            )

        except Exception as e:
            return render_template("index.html", error=f"{T['processing_error']}: {e}", T=T, lang=lang, all_prodi=[])

    return render_template("index.html", T=T, lang=lang, all_prodi=[])


@app.route("/download/<filename>")
def download_file(filename):
    path = os.path.join(OUTPUT_FOLDER, filename)
    if os.path.exists(path):
        return send_file(path, as_attachment=True)
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5002, debug=True)

