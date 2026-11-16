import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';

import App from '@/App';
import '@/index.css';
import 'leaflet/dist/leaflet.css';

const container = document.getElementById('root');
if (!container) {
  throw new Error('Не знайдено кореневий елемент #root');
}

createRoot(container).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
