// Settings come from .env (see .env.example).
const SERVER_URL = (import.meta.env.VITE_SERVER_URL || 'https://unimate.runasp.net').replace(
  /\/+$/,
  '',
);

export const API_BASE_URL = `${SERVER_URL}/api`;
export const IMAGE_BASE = `${SERVER_URL}/`;
export const STRIPE_PUBLISHABLE_KEY: string = import.meta.env.VITE_STRIPE_PUBLISHABLE_KEY || '';
