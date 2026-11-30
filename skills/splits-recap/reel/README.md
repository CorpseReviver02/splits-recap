# Splits reel

`SplitsReel.tsx` is a Remotion 4 composition. `scripts/reel.py` copies it into a Remotion project's `src/splits/` and renders it.
Register it once in that project's `src/Root.tsx`:

```tsx
import { SplitsReel } from "./splits/SplitsReel";
// inside RemotionRoot:
<Composition id="SplitsReel" component={SplitsReel} durationInFrames={750} fps={30} width={1080} height={1920}
  defaultProps={{} as any} />
```

Scenes: hook count-up (0-3.5 s), sport hours race by month (3.5-11 s), this year vs last year line (11-16 s), best efforts (16-20 s),
type labels (20-22.5 s), closer (22.5-25 s). The Story backdrop pans once across all ten slides underneath.
