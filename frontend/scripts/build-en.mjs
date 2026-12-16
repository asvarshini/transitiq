import fs from 'node:fs';
import path from 'node:path';

const file = path.resolve(import.meta.dirname, '../src/locales/en/translation.json');
const en = JSON.parse(fs.readFileSync(file, 'utf8'));

const add = {
  a11y: {
    fallbackNote: 'Missing translations are shown in English.',
    quickTitle: 'Travel assistance, not labels',
    quickNote: 'Turn on the options you want: step-free routes, avoid stairs, wheelchair friendly or only verified access. You are never asked to share a diagnosis.',
  },
  admin: {
    alertCreated: 'A community alert was created for this verified report.',
    alerts: 'Active alerts',
    assistant: 'Assistant mode',
    chooseZip: 'Choose a .zip file first.',
    dataSources: 'Data sources',
    database: 'Database',
    dataset: 'Dataset',
    geocoding: 'Geocoding',
    importDone: 'GTFS import completed.',
    joined: 'Joined',
    serverTime: 'Server time',
    status: 'Status',
    statusUpdated: 'Report status updated.',
    stopsRoutes: 'Stops / routes',
  },
  auth: {
    demoNote: 'Use these default accounts created on first start. Change the passwords with environment variables before any public deployment.',
    demoSecurity: 'Default passwords are for local demo use only. Set ADMIN_PASSWORD and DEMO_USER_PASSWORD in the backend environment before deployment.',
    errorEmail: 'Enter a valid email address.',
    errorName: 'Enter a name with at least 2 characters.',
    errorPassword: 'Enter your password.',
    fillDemoAdmin: 'Fill admin login',
    signedInText: 'You are signed in as {{name}} ({{email}}).',
    signedInTitle: 'You are signed in',
  },
  chat: {
    llmTag: 'LLM assisted',
    voiceInput: 'Speak your request',
    welcome: 'Hello! I am the TRANSITIQ travel assistant. Tell me where you want to go, for example: From Bengaluru to Mysuru.',
  },
  community: {
    formNote: "Reports start as 'User reported (not verified)'. A moderator can change the status later.",
    photoAlt: 'Photo attached to the community report',
  },
  data: {
    p1: 'TRANSITIQ uses a hand-built demo transport dataset for Karnataka: sample bus, city bus, metro and train routes with sample fares, travel times and accessibility labels. It is not real-time data and not official operator data.',
    p2: 'Location search combines a local Karnataka gazetteer with OpenStreetMap Nominatim when you are online. Administrators can import static GTFS zip files in the admin dashboard.',
    p3: 'The app never shows live vehicle positions. Delay values are clearly labelled rule-based estimates, and accessibility is only called verified when the dataset says so.',
    title: 'About the data',
  },
  disruptions: { routeSelected: 'Alternative route selected.' },
  features: {
    title: 'Built for every traveller',
    f1Title: 'Multimodal journey planning',
    f1Text: 'Compare bus, city bus, metro, train and walking options. Every recommendation explains why it was chosen.',
    f2Title: 'Accessibility first',
    f2Text: 'Step-free filters, verified-access option, senior mode, high contrast, large text and screen-reader-friendly structure.',
    f3Title: '13 languages and voice',
    f3Text: 'Use the app in 13 Indian languages with voice input and spoken route steps where your browser supports them.',
    f4Title: 'AI travel assistant',
    f4Text: 'Ask for a journey in natural language. The assistant calls the real planner and never invents schedules or fares.',
    f5Title: 'Community reports',
    f5Text: 'Report broken lifts, blocked footpaths and crowding. Reports stay unverified until a moderator checks them.',
    f6Title: 'Transparent data',
    f6Text: 'Every route shows its data source, estimate type and update time. Live feeds are never faked.',
  },
  general: {
    clear: 'Clear',
    micDenied: 'Microphone permission was not granted.',
    offlineCached: 'You are offline. Showing saved data from this device.',
    rateLimited: 'Too many requests. Please wait a moment and try again.',
    voiceError: 'Voice input failed. Please try again or type instead.',
    voiceInput: 'Voice input',
    voiceLangUnsupported: 'Speech recognition may not support this language in your browser. Please type instead.',
    voicePlanError: 'Voice request failed. Please try again.',
  },
  hero: {
    kicker: 'Karnataka public transport planner',
    voiceChip: 'Read routes aloud',
    voiceChipSub: 'Voice input and spoken steps in 13 languages',
  },
  notifications: {
    markRead: 'Mark as read',
    testBody: 'Browser notifications are enabled for TRANSITIQ while this tab is open.',
  },
  planner: {
    accessNote: "Step-free filters remove routes known to require stairs. Stops labelled 'Accessibility not verified' are shown honestly and are never treated as verified accessible.",
    accessibilityNeeds: 'Accessibility needs',
    compareMax: 'You can compare up to 3 routes.',
    favAdded: 'Added to favourite locations.',
    fitRoute: 'Fit route to map',
    layerAlerts: 'Alerts',
    layerReports: 'Reports',
    layerRoutes: 'Routes',
    layerStops: 'Stops',
    locationSet: 'Location set.',
    mapLayers: 'Map layers',
    mapNote: 'Map data © OpenStreetMap contributors. Routes are drawn between stops.',
    mapPickActive: 'Click the map to choose a point.',
    mapTitle: 'Route map',
    myLocation: 'My location',
    noFiltered: 'No routes match these filters.',
    noResultsText: 'Try another place, change the time, or widen your options.',
    pickedOnMap: 'Picked {{place}} on the map.',
    recentFavourites: 'Favourites and recent places',
    resetFilters: 'Reset filters',
    voicePlan: 'Speak a journey request',
  },
  profile: {
    historyCleared: 'History cleared.',
    prefsAutoSave: 'Preferences save automatically and stay on your account.',
    privacyNote: 'Recent searches are stored to help you plan again. You can clear them at any time.',
    role: 'Role',
  },
  route: {
    accessUnknownShort: 'Accessibility not verified',
    compareMetric: 'Metric',
    compareTitle: 'Compare routes',
    confidenceLow: 'low confidence',
    estimateNote: 'Estimates use a transparent rule and are not live data.',
    facilities: 'Known facilities (demo data)',
    facility_accessible_toilet: 'Accessible toilet',
    facility_lift: 'Lift',
    facility_ramp: 'Ramp',
    facility_tactile_paving: 'Tactile paving',
    free: 'Free',
    onMap: 'Shown on map',
    optionN: 'Option {{n}}',
    towards: 'towards {{stop}}',
    viaStops: 'Via: {{stops}}',
    waitMinutes: 'wait about {{min}} min',
  },
};

for (const [group, entries] of Object.entries(add)) {
  en[group] = { ...(en[group] || {}), ...entries };
}

const remove = [
  ['admin', 'demoNotice'], ['admin', 'recentErrors'], ['chat', 'voiceUnsupported'], ['disruptions', 'close'],
  ['general', 'cancel'], ['general', 'errorRequired'], ['general', 'loadingMap'], ['general', 'meters'],
  ['general', 'minutes'], ['general', 'pickOnMap'], ['planner', 'mapHint'], ['planner', 'recent'],
  ['profile', 'prefsSaved'], ['route', 'arriveAt'], ['route', 'upcomingStops'],
];
for (const [group, key] of remove) {
  if (en[group]) delete en[group][key];
}

fs.writeFileSync(file, JSON.stringify(en, null, 2) + '\n');
console.log('en updated');
