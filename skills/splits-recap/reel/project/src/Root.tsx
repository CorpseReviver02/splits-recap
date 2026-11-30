import { Composition } from "remotion";
import { SplitsReel } from "./splits/SplitsReel";

export const RemotionRoot = () => (
  <Composition id="SplitsReel" component={SplitsReel} durationInFrames={750} fps={30} width={1080} height={1920} defaultProps={{} as any} />
);
