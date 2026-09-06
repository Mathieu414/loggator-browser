export interface LocationPoint {
	id: string;
	lat: number;
	lon: number;
	elevation: number;
	timestamp: number;
	speed: number;
}

export interface EventOut {
	name: string;
	date: string;
	event_url: string;
	export_url: string;
	page_url: string;
	location: LocationPoint | null;
}

export interface EventsPage {
	total: number;
	page: number;
	page_size: number;
	events: EventOut[];
}

export interface MapEventsOut {
	total_filtered: number;
	events: EventOut[];
}

export interface StatusOut {
	total_events: number;
	db_last_modified: string | null;
}
