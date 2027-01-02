import { ActionPlan } from "./components/ActionPlan";
import { TrustTools } from "./components/TrustTools";
import { FraudCheck } from "./components/FraudCheck";
import { BackgroundShield } from "./components/ScanShield";

import { useCallback, useEffect, useState } from "react";
import { AuthenticitySection } from "./components/AuthenticitySection";
import { FeaturesSection } from "./components/FeaturesSection";
import { Footer } from "./components/Footer";
import { HeroSection } from "./components/HeroSection";
import { HowItWorksSection } from "./components/HowItWorksSection";
import { IntakeConsole } from "./components/IntakeConsole";
import { Navbar } from "./components/Navbar";
import { ScanDashboard } from "./components/ScanDashboard";
import { ApiError, fetchHealth } from "./lib/api";
import type { HealthResponse } from "./types/api";

export function App() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthLoading, setHealthLoading] = useState(true);
  const [healthError, setHealthError] = useState<string | null>(null);
  const [lastCheckedAt, setLastCheckedAt] = useState<string | null>(null);

  const loadHealth = useCallback(async () => {
    setHealthLoading(true);
    setHealthError(null);
    try {
      const data = await fetchHealth();
      setHealth(data);
      setLastCheckedAt(new Date().toLocaleTimeString());
    } catch (err) {
      setHealth(null);
      if (err instanceof ApiError) {
        setHealthError(err.message);
      } else {
        setHealthError("Unable to reach /api/health.");
      }
      setLastCheckedAt(new Date().toLocaleTimeString());
    } finally {
      setHealthLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    fetchHealth()
      .then((data) => {
        if (!active) return;
        setHealth(data);
        setHealthError(null);
        setLastCheckedAt(new Date().toLocaleTimeString());
      })
      .catch((err) => {
        if (!active) return;
        setHealth(null);
        setHealthError(
          err instanceof ApiError ? err.message : "Unable to reach /api/health.",
        );
        setLastCheckedAt(new Date().toLocaleTimeString());
      })
      .finally(() => {
        if (active) setHealthLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="min-h-screen bg-canvas text-ink">
      <BackgroundShield />
      <Navbar
        health={health}
        healthLoading={healthLoading}
        healthError={healthError}
        onRefreshHealth={() => void loadHealth()}
      />

      <div className="min-w-0 lg:ml-[258px]">
      <main>
        <HeroSection
          health={health}
          healthLoading={healthLoading}
          healthError={healthError}
          lastCheckedAt={lastCheckedAt}
          onRefreshHealth={() => void loadHealth()}
        />

        <ScanDashboard />

        <FraudCheck />
        <ActionPlan />
        <TrustTools />
        <IntakeConsole onIntakeRecorded={() => void loadHealth()} />
        <FeaturesSection />
        <AuthenticitySection health={health} />
        <HowItWorksSection />
      </main>

      <Footer />
      </div>
    </div>
  );
}

export default App;
