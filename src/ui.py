#!/usr/bin/env python3
"""
Loggator Events Search UI

A Streamlit app for searching through scraped events
"""

from datetime import date
import streamlit as st
from backend.app.scraper import search_events, load_events_from_db, parse_location_data, parse_event_date, filter_by_date

PAGE_SIZE = 20

def load_events(db_file='private_events.db'):
    """Load events from the SQLite DB"""
    events = load_events_from_db(db_file)
    if not events:
        st.error(f"DB file {db_file} not found or empty. Please run the scraper first.")
    return events

def format_event_date(event):
    event_date = parse_event_date(event)
    return event_date.strftime('%d/%m/%Y') if event_date else (event.get('date') or 'Date inconnue')

def render_event_card(event):
    with st.container(border=True):
        col_info, col_location = st.columns([3, 1])

        with col_info:
            st.markdown(f"**{event['name']}**")
            st.caption(format_event_date(event))

            link_cols = st.columns(2)
            with link_cols[0]:
                if event.get('event_url'):
                    st.link_button("Voir l'événement", event['event_url'], width='stretch')
            with link_cols[1]:
                if event.get('export_url'):
                    st.link_button("Export", event['export_url'], width='stretch')

        with col_location:
            point = parse_location_data(event.get('location_data', ''))
            if point:
                st.caption(f"📍 {point['lat']:.4f}, {point['lon']:.4f}")
                maps_url = f"https://www.google.com/maps?q={point['lat']},{point['lon']}"
                st.link_button("Ouvrir la carte", maps_url, width='stretch')
            else:
                st.caption("Pas de localisation")

def render_paginated_results(events):
    total_pages = max(1, (len(events) - 1) // PAGE_SIZE + 1)
    st.session_state.setdefault('search_page_num', 0)
    st.session_state.search_page_num = min(st.session_state.search_page_num, total_pages - 1)

    page_num = st.session_state.search_page_num
    start = page_num * PAGE_SIZE
    page_events = events[start:start + PAGE_SIZE]

    for event in page_events:
        render_event_card(event)

    nav_cols = st.columns([1, 2, 1])
    with nav_cols[0]:
        if st.button("← Précédent", disabled=page_num == 0):
            st.session_state.search_page_num -= 1
            st.rerun()
    with nav_cols[1]:
        st.markdown(f"<div style='text-align: center'>Page {page_num + 1} / {total_pages}</div>", unsafe_allow_html=True)
    with nav_cols[2]:
        if st.button("Suivant →", disabled=page_num >= total_pages - 1):
            st.session_state.search_page_num += 1
            st.rerun()

def search_page():
    st.title("Recherche d'événements sur Loggator")
    st.markdown("Cherche un entraînement sur tous ceux publiés sur Loggator !")

    events = load_events()
    if not events:
        st.stop()

    with st.form("search_form"):
        search_term = st.text_input("Rentre les attributs (nom ou date)", "")

        col1, col2 = st.columns(2)
        with col1:
            start_date = st.date_input("Date de début", value=None)
        with col2:
            end_date = st.date_input("Date de fin", value=None)

        if st.form_submit_button("Rechercher"):
            st.session_state.search_page_num = 0

    filtered_events = search_events(events, search_term) if search_term else events
    if start_date or end_date:
        filtered_events = [event for event in filtered_events if filter_by_date(event, start_date, end_date)]

    # Most recent events first; events with an unparseable date sink to the bottom
    filtered_events = sorted(filtered_events, key=lambda e: parse_event_date(e) or date.min, reverse=True)

    st.subheader(f"{len(filtered_events)} événement(s)")

    if not filtered_events:
        st.info("Aucun événement ne correspond à ces critères.")
        st.stop()

    render_paginated_results(filtered_events)

def main():
    st.set_page_config(page_title="Loggator Events", layout="wide")

    pg = st.navigation([
        st.Page(search_page, title="Recherche", default=True),
        st.Page("pages/1_Carte.py", title="Carte"),
    ])
    pg.run()

if __name__ == "__main__":
    main()
