/** Спільна карта на Leaflet + OpenStreetMap - без ключів API. */

import { Box } from '@mui/material';
import L from 'leaflet';
import { MapContainer, Marker, Polyline, Popup, TileLayer } from 'react-leaflet';

export interface MapMarker {
  id: string | number;
  lat: number;
  lng: number;
  color: string;
  label: string;
  order?: number;
}

const KYIV_CENTER: [number, number] = [50.4501, 30.5234];

function dotIcon(color: string, order?: number): L.DivIcon {
  const badge = order != null ? `<span>${order}</span>` : '';
  return L.divIcon({
    className: 'courier-map-marker',
    html: `<div style="
      width: 26px; height: 26px; border-radius: 50%;
      background: ${color}; border: 2px solid white;
      box-shadow: 0 1px 4px rgba(0,0,0,0.35);
      display: flex; align-items: center; justify-content: center;
      color: white; font-size: 12px; font-weight: 600; font-family: sans-serif;
    ">${badge}</div>`,
    iconSize: [26, 26],
    iconAnchor: [13, 13],
  });
}

export function MapView({
  markers,
  routeLine = false,
  height = 420,
}: {
  markers: MapMarker[];
  routeLine?: boolean;
  height?: number;
}) {
  const center: [number, number] =
    markers.length > 0 ? [markers[0].lat, markers[0].lng] : KYIV_CENTER;

  return (
    <Box sx={{ height, borderRadius: 2, overflow: 'hidden', '& .leaflet-container': { height: '100%' } }}>
      <MapContainer center={center} zoom={markers.length > 0 ? 13 : 6} scrollWheelZoom>
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        {routeLine && markers.length > 1 ? (
          <Polyline
            positions={markers.map((marker) => [marker.lat, marker.lng])}
            pathOptions={{ color: '#1B5E9B', weight: 3, dashArray: '6 8' }}
          />
        ) : null}
        {markers.map((marker) => (
          <Marker
            key={marker.id}
            position={[marker.lat, marker.lng]}
            icon={dotIcon(marker.color, marker.order)}
          >
            <Popup>{marker.label}</Popup>
          </Marker>
        ))}
      </MapContainer>
    </Box>
  );
}
