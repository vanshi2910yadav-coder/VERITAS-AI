import { motion, useReducedMotion } from "framer-motion";
import { ShieldCheck } from "lucide-react";

export function BackgroundShield() {
  return (
    <div aria-hidden="true" className="pointer-events-none fixed inset-0 z-30 flex items-center justify-center overflow-hidden lg:left-[258px]">
      <ShieldCheck className="h-[70vmin] w-[70vmin] text-brand opacity-[0.05]" strokeWidth={0.6} />
    </div>
  );
}

export function ScanShield({ active }: { active: boolean }) {
  const still = useReducedMotion();
  if (!active) return null;

  return (
    <div role="status" className="pointer-events-none fixed inset-0 z-[60] flex flex-col items-center justify-center bg-canvas/70 backdrop-blur-sm">
      <div className="relative flex h-56 w-56 items-center justify-center">
        {!still &&
          [0, 0.6, 1.2].map((delay) => (
            <motion.span key={delay} className="absolute inset-0 rounded-full border-2 border-brand2"
              initial={{ scale: 0.5, opacity: 0.8 }} animate={{ scale: 1.25, opacity: 0 }}
              transition={{ duration: 1.8, delay, repeat: Infinity }} />
          ))}
        <ShieldCheck className="h-36 w-36 text-brand" strokeWidth={1} />
        {!still && (
          <motion.span className="absolute h-1 w-40 rounded-full bg-brand2 shadow-[0_0_18px_4px_#8b5cf6]"
            animate={{ y: [-70, 70, -70] }} transition={{ duration: 1.6, repeat: Infinity, ease: "easeInOut" }} />
        )}
      </div>
      <p className="mt-4 text-sm font-semibold text-ink">Inspecting for threats…</p>
    </div>
  );
}
