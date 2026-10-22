import { Config } from "@remotion/cli/config";

// Transparent overlays: PNG frames → ProRes 4444 with alpha (set per render on the CLI too).
Config.setVideoImageFormat("png");
Config.setConcurrency(6);
