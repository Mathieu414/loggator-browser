#!/usr/bin/env python3
"""
Loggator Events Map

Streamlit page showing all scraped events with location data on a single map.
"""

import os
import streamlit as st
import folium
from folium.plugins import MarkerCluster
from streamlit_folium import st_folium
from backend.app.scraper import load_events_from_db, parse_location_data, search_events, parse_event_date, filter_by_date

@st.cache_data(show_spinner=False)
def _load_events_cached(db_file, mtime):
    # mtime busts the cache whenever the DB file changes on disk
    return load_events_from_db(db_file)

def load_events(db_file='private_events.db'):
    if not os.path.exists(db_file):
        st.error(f"DB file {db_file} not found. Please run the scraper first.")
        return []
    return _load_events_cached(db_file, os.path.getmtime(db_file))

@st.cache_data(show_spinner="Construction de la carte...")
def build_map(events_with_location):
    m = folium.Map(location=[46.2, 2.2], zoom_start=6)
    cluster = MarkerCluster().add_to(m)

    for event in events_with_location:
        point = parse_location_data(event.get('location_data', ''))
        if not point:
            continue

        popup_html = f"""
        <div style='width: 200px'>
            <b>{event['name']}</b><br>
            <i>{event['date']}</i><br>
            <a href="{event['event_url']}" target="_blank">Event page</a><br>
            <a href="{event['export_url']}" target="_blank">Map</a>
        </div>
        """

        folium.Marker(
            location=[point['lat'], point['lon']],
            popup=folium.Popup(popup_html, max_width=300),
            tooltip=event['name'],
            icon=folium.Icon(color='blue', icon='info-sign')
        ).add_to(cluster)

    return m

def main():
    st.title("Carte des événements")
    st.markdown("Visualise tous les événements ayant des données de localisation.")

    events = load_events()
    if not events:
        st.stop()

    # Guard against stray bad dates in the source data (e.g. a typo'd year)
    # skewing the picker's bounds
    event_dates = [d for d in (parse_event_date(e) for e in events) if d and d.year >= 2000]
    min_date = min(event_dates) if event_dates else None
    max_date = max(event_dates) if event_dates else None

    with st.form("filter_form"):
        search_term = st.text_input("Filtrer par nom", "", help="Cherche dans le nom et la date brute de l'événement")

        col1, col2 = st.columns(2)
        with col1:
            start_date = st.date_input("Date de début", value=None, min_value=min_date, max_value=max_date)
        with col2:
            end_date = st.date_input("Date de fin", value=None, min_value=min_date, max_value=max_date)

        st.form_submit_button("Filtrer")

    filtered_events = search_events(events, search_term) if search_term else events
    if start_date or end_date:
        filtered_events = [e for e in filtered_events if filter_by_date(e, start_date, end_date)]

    events_with_location = tuple(e for e in filtered_events if e.get('location_data'))

    active_filters = []
    if search_term:
        active_filters.append(f"nom contient « {search_term} »")
    if start_date:
        active_filters.append(f"à partir du {start_date.strftime('%d/%m/%Y')}")
    if end_date:
        active_filters.append(f"jusqu'au {end_date.strftime('%d/%m/%Y')}")
    if active_filters:
        st.caption("Filtres actifs : " + " · ".join(active_filters))

    st.write(f"{len(events_with_location)}/{len(filtered_events)} événements filtrés ont des données de localisation ({len(events)} événements au total)")

    if not events_with_location:
        st.info("Aucun événement avec données de localisation à afficher.")
        st.stop()

    event_map = build_map(events_with_location)
    st_folium(event_map, width=None, height=600, use_container_width=True, returned_objects=[])

if __name__ == "__main__":
    main()
