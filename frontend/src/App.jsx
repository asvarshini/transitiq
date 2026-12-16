import { useEffect, useState } from 'react';
import { Route, Routes, useLocation } from 'react-router-dom';
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion';
import Navbar from './components/Navbar';
import AccessibilityPanel from './components/AccessibilityPanel';
import HomePage from './pages/HomePage';
import AssistantPage from './pages/AssistantPage';
import CommunityPage from './pages/CommunityPage';
import AuthPage from './pages/AuthPage';
import ProfilePage from './pages/ProfilePage';
import AdminPage from './pages/AdminPage';
import NotFoundPage from './pages/NotFoundPage';
import { useSettings } from './context/SettingsContext';

function ScrollToTop() {
  const { pathname, hash } = useLocation();
  useEffect(() => {
    if (!hash) window.scrollTo(0, 0);
  }, [pathname, hash]);
  return null;
}

export default function App() {
  const location = useLocation();
  const reduce = useReducedMotion();
  const { settings } = useSettings();
  const [a11yOpen, setA11yOpen] = useState(false);
  const skipMotion = reduce || settings.reducedMotion;

  return (
    <>
      <ScrollToTop />
      <Navbar onOpenA11y={() => setA11yOpen(true)} />
      <AnimatePresence mode="wait" initial={false}>
        <motion.div
          key={location.pathname}
          initial={skipMotion ? false : { opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          exit={skipMotion ? { opacity: 1 } : { opacity: 0 }}
          transition={{ duration: 0.2 }}
        >
          <Routes location={location}>
            <Route path="/" element={<HomePage />} />
            <Route path="/assistant" element={<AssistantPage />} />
            <Route path="/community" element={<CommunityPage />} />
            <Route path="/auth" element={<AuthPage />} />
            <Route path="/profile" element={<ProfilePage onOpenA11y={() => setA11yOpen(true)} />} />
            <Route path="/admin" element={<AdminPage />} />
            <Route path="*" element={<NotFoundPage />} />
          </Routes>
        </motion.div>
      </AnimatePresence>
      <AccessibilityPanel open={a11yOpen} onClose={() => setA11yOpen(false)} />
    </>
  );
}
