import { useRef } from "react";
import { useScroll, useTransform } from "motion/react";
import type { MotionValue } from "motion/react";
import * as m from "motion/react-m";
import { useMotionAllowed } from "./useMotionAllowed.ts";

/** Titular que se enciende palabra por palabra mientras se baja. */
export function ScrollWords({ id, text }: { id: string; text: string }) {
  const ref = useRef<HTMLHeadingElement>(null);
  const { scrollYProgress } = useScroll({
    target: ref,
    offset: ["start 0.9", "end 0.5"],
  });
  const allowed = useMotionAllowed();
  const words = text.split(" ");
  return (
    <h2 id={id} ref={ref} className="scroll-words">
      {allowed
        ? words.map((word, index) => (
            <Word
              key={`${String(index)}-${word}`}
              progress={scrollYProgress}
              from={index / words.length}
              to={(index + 1) / words.length}
            >
              {index < words.length - 1 ? `${word} ` : word}
            </Word>
          ))
        : text}
    </h2>
  );
}

function Word({
  progress,
  from,
  to,
  children,
}: {
  progress: MotionValue<number>;
  from: number;
  to: number;
  children: string;
}) {
  const opacity = useTransform(progress, [from, to], [0.25, 1]);
  return <m.span style={{ opacity }}>{children}</m.span>;
}
