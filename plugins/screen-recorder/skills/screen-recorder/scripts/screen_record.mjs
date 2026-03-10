#!/usr/bin/env node
/**
 * screen_record.mjs — FFmpeg screen recording control for Claude Code
 *
 * Subcommands:
 *   record       Start desktop recording (runs until stopped)
 *   stop         Signal graceful stop
 *   info         Show current recording state
 *   extract      Extract frames at intervals + manifest JSON
 *   generate-ass Generate ASS subtitle file from captions JSON
 *   compose      Trim + burn subtitles + output WebM
 */

import { spawn, execSync } from "child_process";
import fs from "fs";
import path from "path";
import os from "os";

// ── Constants ────────────────────────────────────────────
const STATE_DIR = path.join(os.tmpdir(), "screen-recorder-state");
const STATE_FILE = path.join(STATE_DIR, "state.json");
const STOP_SIGNAL = path.join(STATE_DIR, ".stop");

const GAP_BETWEEN_CAPTIONS = 0.2; // seconds
const MIN_CAPTION_DURATION = 3.0; // seconds

// ── FFmpeg Discovery ─────────────────────────────────────
function findFFmpeg() {
  // First, check if ffmpeg is on PATH by running `where ffmpeg`.
  // We don't use the returned path directly because `where` outputs
  // in the system OEM code page (e.g. CP932), which gets garbled
  // when decoded as UTF-8 if the path contains non-ASCII characters.
  // Since we spawn with shell: true, just returning "ffmpeg" is enough.
  try {
    execSync("where ffmpeg", { stdio: ["pipe", "pipe", "pipe"] });
    return "ffmpeg";
  } catch {}

  // Fallback: winget packages directory
  const localAppData = process.env.LOCALAPPDATA || "";
  if (localAppData) {
    const wingetDir = path.join(
      localAppData,
      "Microsoft",
      "WinGet",
      "Packages"
    );
    if (fs.existsSync(wingetDir)) {
      const found = findExeRecursive(wingetDir, "ffmpeg.exe", 5);
      if (found) return found;
    }
  }
  return null;
}

function findExeRecursive(dir, filename, maxDepth) {
  if (maxDepth <= 0) return null;
  try {
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      const fullPath = path.join(dir, entry.name);
      if (
        entry.isFile() &&
        entry.name.toLowerCase() === filename.toLowerCase()
      ) {
        return fullPath;
      }
      if (entry.isDirectory()) {
        const found = findExeRecursive(fullPath, filename, maxDepth - 1);
        if (found) return found;
      }
    }
  } catch {}
  return null;
}

// ── Utilities ────────────────────────────────────────────
function timestamp() {
  const d = new Date();
  const p = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}${p(d.getMonth() + 1)}${p(d.getDate())}_${p(d.getHours())}${p(d.getMinutes())}${p(d.getSeconds())}`;
}

function formatAssTime(sec) {
  const h = Math.floor(sec / 3600);
  const m = Math.floor((sec % 3600) / 60);
  const s = Math.floor(sec % 60);
  const cs = Math.floor((sec % 1) * 100);
  return `${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}.${String(cs).padStart(2, "0")}`;
}

function parseFlag(args, name, defaultVal) {
  const idx = args.indexOf(name);
  if (idx === -1 || idx + 1 >= args.length) return defaultVal;
  return args[idx + 1];
}

function parseFlagFloat(args, name, defaultVal) {
  const v = parseFlag(args, name, null);
  return v !== null ? parseFloat(v) : defaultVal;
}

function parseFlagInt(args, name, defaultVal) {
  const v = parseFlag(args, name, null);
  return v !== null ? parseInt(v, 10) : defaultVal;
}

// ── record ───────────────────────────────────────────────
async function cmdRecord(args) {
  const outputDir = parseFlag(args, "--output", ".");
  const name = parseFlag(args, "--name", "screen");
  const framerate = parseFlagInt(args, "--framerate", 30);

  const ffmpeg = findFFmpeg();
  if (!ffmpeg) {
    console.error(
      "ERROR: ffmpeg not found. Install: winget install Gyan.FFmpeg"
    );
    process.exit(1);
  }

  fs.mkdirSync(outputDir, { recursive: true });
  fs.mkdirSync(STATE_DIR, { recursive: true });
  if (fs.existsSync(STOP_SIGNAL)) fs.unlinkSync(STOP_SIGNAL);

  const ts = timestamp();
  const outputFile = path.resolve(outputDir, `${name}_raw_${ts}.mkv`);

  console.log("[screen-recorder] Recording started");
  console.log(`  Output: ${outputFile}`);
  console.log(`  Framerate: ${framerate} fps`);
  console.log("  Stop: run 'node screen_record.mjs stop'");

  const proc = spawn(
    ffmpeg,
    [
      "-f",
      "gdigrab",
      "-framerate",
      String(framerate),
      "-i",
      "desktop",
      "-c:v",
      "libx264",
      "-preset",
      "ultrafast",
      "-crf",
      "18",
      "-y",
      outputFile,
    ],
    { stdio: ["pipe", "pipe", "pipe"], shell: true }
  );

  const state = {
    pid: proc.pid,
    outputFile,
    name,
    ts,
    startTime: Date.now(),
    framerate,
  };
  fs.writeFileSync(STATE_FILE, JSON.stringify(state, null, 2));

  let stderr = "";
  proc.stderr.on("data", (d) => {
    stderr += d.toString();
  });

  // Poll for stop signal
  const poll = setInterval(() => {
    if (fs.existsSync(STOP_SIGNAL)) {
      clearInterval(poll);
      console.log("\n[screen-recorder] Stop signal received, finalizing...");
      try {
        proc.stdin.write("q");
      } catch {}
    }
  }, 500);

  return new Promise((resolve) => {
    proc.on("close", (code) => {
      clearInterval(poll);
      const duration = ((Date.now() - state.startTime) / 1000).toFixed(1);

      state.endTime = Date.now();
      state.duration = parseFloat(duration);
      state.exitCode = code;
      fs.writeFileSync(STATE_FILE, JSON.stringify(state, null, 2));
      if (fs.existsSync(STOP_SIGNAL)) fs.unlinkSync(STOP_SIGNAL);

      if (fs.existsSync(outputFile)) {
        const size = (fs.statSync(outputFile).size / 1024 / 1024).toFixed(1);
        console.log("[screen-recorder] Recording complete");
        console.log(`  Duration: ${duration}s`);
        console.log(`  File: ${outputFile}`);
        console.log(`  Size: ${size} MB`);
      } else {
        console.error(`[screen-recorder] FFmpeg exited with code ${code}`);
        const tail = stderr.split("\n").slice(-5).join("\n");
        if (tail) console.error(`  ${tail}`);
      }
      resolve();
    });

    proc.on("error", (err) => {
      clearInterval(poll);
      console.error(`[screen-recorder] FFmpeg error: ${err.message}`);
      resolve();
    });
  });
}

// ── stop ─────────────────────────────────────────────────
function cmdStop() {
  if (!fs.existsSync(STATE_FILE)) {
    console.error("ERROR: No active recording found (no state file)");
    process.exit(1);
  }
  const state = JSON.parse(fs.readFileSync(STATE_FILE, "utf-8"));

  if (state.endTime) {
    console.log("[screen-recorder] Recording already finished");
    console.log(`  File: ${state.outputFile}`);
    return;
  }

  fs.mkdirSync(STATE_DIR, { recursive: true });
  fs.writeFileSync(STOP_SIGNAL, String(Date.now()));
  console.log("[screen-recorder] Stop signal sent");
  console.log(`  Recording: ${state.outputFile}`);
}

// ── info ─────────────────────────────────────────────────
function cmdInfo() {
  if (!fs.existsSync(STATE_FILE)) {
    console.log("[screen-recorder] No recording state found");
    return;
  }
  const state = JSON.parse(fs.readFileSync(STATE_FILE, "utf-8"));
  console.log(JSON.stringify(state, null, 2));
}

// ── extract ──────────────────────────────────────────────
function cmdExtract(args) {
  const input = parseFlag(args, "--input", null);
  const outputDir = parseFlag(args, "--output", null);
  const interval = parseFlagInt(args, "--interval", 3);
  const maxFrames = parseFlagInt(args, "--max-frames", 100);

  if (!input || !outputDir) {
    console.error("Usage: extract --input <video> --output <dir> [--interval 3] [--max-frames 100]");
    process.exit(1);
  }

  const ffmpeg = findFFmpeg();
  if (!ffmpeg) {
    console.error("ERROR: ffmpeg not found");
    process.exit(1);
  }

  fs.mkdirSync(outputDir, { recursive: true });

  // Get video duration first
  let duration = 0;
  try {
    const probe = execSync(
      `"${ffmpeg}" -i "${input}" -f null - 2>&1`,
      { encoding: "utf-8", shell: true, timeout: 30000 }
    );
    // Parse "Duration: HH:MM:SS.cc"
    const match = probe.match(/Duration:\s*(\d+):(\d+):(\d+)\.(\d+)/);
    if (match) {
      duration =
        parseInt(match[1]) * 3600 +
        parseInt(match[2]) * 60 +
        parseInt(match[3]) +
        parseInt(match[4]) / 100;
    }
  } catch (e) {
    // Try to extract from stderr
    const match = e.stdout?.match(/Duration:\s*(\d+):(\d+):(\d+)\.(\d+)/) ||
      e.stderr?.match(/Duration:\s*(\d+):(\d+):(\d+)\.(\d+)/);
    if (match) {
      duration =
        parseInt(match[1]) * 3600 +
        parseInt(match[2]) * 60 +
        parseInt(match[3]) +
        parseInt(match[4]) / 100;
    }
  }

  console.log(`[screen-recorder] Extracting frames`);
  console.log(`  Input: ${input}`);
  console.log(`  Interval: ${interval}s`);
  if (duration > 0) console.log(`  Duration: ${duration.toFixed(1)}s`);

  // Extract frames using fps filter
  const fpsFilter = `fps=1/${interval}`;
  const framePattern = path.join(outputDir, "frame_%04d.png");

  try {
    execSync(
      `"${ffmpeg}" -i "${input}" -vf "${fpsFilter}" -frames:v ${maxFrames} -y "${framePattern}" 2>&1`,
      { encoding: "utf-8", shell: true, timeout: 300000 }
    );
  } catch (e) {
    // FFmpeg often exits non-zero but still produces output
    // Check if frames were actually created
  }

  // Build manifest
  const files = fs
    .readdirSync(outputDir)
    .filter((f) => f.match(/^frame_\d+\.png$/))
    .sort();

  const manifest = {
    video: path.resolve(input),
    interval,
    duration,
    frameCount: files.length,
    frames: files.map((f, i) => ({
      index: i + 1,
      timestamp: i * interval,
      file: f,
      path: path.join(outputDir, f),
    })),
  };

  const manifestPath = path.join(outputDir, "manifest.json");
  fs.writeFileSync(manifestPath, JSON.stringify(manifest, null, 2));

  console.log(`  Frames extracted: ${files.length}`);
  console.log(`  Manifest: ${manifestPath}`);
}

// ── generate-ass ─────────────────────────────────────────
function cmdGenerateAss(args) {
  const captionsFile = parseFlag(args, "--captions", null);
  const output = parseFlag(args, "--output", null);
  const width = parseFlagInt(args, "--width", 1920);
  const height = parseFlagInt(args, "--height", 1080);

  if (!captionsFile || !output) {
    console.error(
      "Usage: generate-ass --captions <json_file> --output <ass_file> [--width 1920] [--height 1080]"
    );
    process.exit(1);
  }

  const raw = JSON.parse(fs.readFileSync(captionsFile, "utf-8"));
  // Accept both { captions: [...] } and bare [...]
  const captions = Array.isArray(raw) ? raw : raw.captions;

  if (!captions || captions.length === 0) {
    console.error("ERROR: No captions found in JSON");
    process.exit(1);
  }

  // Build timings: [start, end, text]
  let timings = captions.map((c) => [c.start, c.end, c.text]);

  // Resolve overlaps
  timings = resolveOverlaps(timings);

  // Generate ASS
  const header =
    "[Script Info]\n" +
    "Title: Screen Recording Captions\n" +
    "ScriptType: v4.00+\n" +
    `PlayResX: ${width}\n` +
    `PlayResY: ${height}\n` +
    "WrapStyle: 0\n" +
    "\n" +
    "[V4+ Styles]\n" +
    "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, " +
    "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, " +
    "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, " +
    "Alignment, MarginL, MarginR, MarginV, Encoding\n" +
    "Style: Caption,BIZ UDPGothic,32,&H00FFFFFF,&H000000FF," +
    "&H00000000,&HC0000000,-1,0,0,0,100,100,1,0,3,14,0,2,30,30,28,1\n" +
    "\n" +
    "[Events]\n" +
    "Format: Layer, Start, End, Style, Name, " +
    "MarginL, MarginR, MarginV, Effect, Text\n";

  const events = timings
    .map(([start, end, text]) => {
      const escaped = text
        .replace(/\\/g, "\\\\")
        .replace(/\{/g, "\\{")
        .replace(/\}/g, "\\}");
      return `Dialogue: 0,${formatAssTime(start)},${formatAssTime(end)},Caption,,0,0,0,,{\\fad(300,300)}${escaped}`;
    })
    .join("\n");

  const assContent = header + events + "\n";
  fs.writeFileSync(output, assContent, "utf-8");
  console.log(`[screen-recorder] ASS subtitle file generated`);
  console.log(`  Captions: ${timings.length}`);
  console.log(`  Output: ${output}`);
}

function resolveOverlaps(timings) {
  if (timings.length <= 1) return timings;
  const result = timings.map((t) => [...t]);
  for (let i = 0; i < result.length - 1; i++) {
    const [curStart, curEnd, curText] = result[i];
    const [nextStart] = result[i + 1];
    const boundary = nextStart - GAP_BETWEEN_CAPTIONS;
    if (curEnd > boundary) {
      if (boundary - curStart >= MIN_CAPTION_DURATION) {
        result[i] = [curStart, boundary, curText];
      } else {
        const newCurEnd = curStart + MIN_CAPTION_DURATION;
        const newNextStart = newCurEnd + GAP_BETWEEN_CAPTIONS;
        const newNextEnd = Math.max(
          result[i + 1][1],
          newNextStart + MIN_CAPTION_DURATION
        );
        result[i] = [curStart, newCurEnd, curText];
        result[i + 1] = [newNextStart, newNextEnd, result[i + 1][2]];
      }
    }
  }
  return result;
}

// ── compose ──────────────────────────────────────────────
function cmdCompose(args) {
  const input = parseFlag(args, "--input", null);
  const assFile = parseFlag(args, "--ass", null);
  const output = parseFlag(args, "--output", null);
  const start = parseFlagFloat(args, "--start", null);
  const end = parseFlagFloat(args, "--end", null);

  if (!input || !output) {
    console.error(
      "Usage: compose --input <video> --output <path.webm> [--ass <file.ass>] [--start <sec>] [--end <sec>]"
    );
    process.exit(1);
  }

  const ffmpeg = findFFmpeg();
  if (!ffmpeg) {
    console.error("ERROR: ffmpeg not found");
    process.exit(1);
  }

  // Build FFmpeg command
  // Use a temp working directory to avoid path encoding issues with ASS filter
  const workDir = fs.mkdtempSync(path.join(os.tmpdir(), "sr-compose-"));
  const tempInput = path.join(workDir, "input.mkv");
  const tempOutput = path.join(workDir, "output.webm");

  fs.copyFileSync(input, tempInput);

  const ffmpegArgs = ["-y"];

  // Trim: input seeking
  if (start !== null) ffmpegArgs.push("-ss", String(start));
  ffmpegArgs.push("-i", "input.mkv");
  if (end !== null) {
    const duration = start !== null ? end - start : end;
    ffmpegArgs.push("-t", String(duration));
  }

  // Video filter: ASS subtitles
  if (assFile) {
    const tempAss = path.join(workDir, "captions.ass");
    fs.copyFileSync(assFile, tempAss);
    ffmpegArgs.push("-vf", "ass=captions.ass");
  }

  // Output: WebM VP9
  ffmpegArgs.push("-c:v", "libvpx-vp9", "-b:v", "2M", "-deadline", "good", "output.webm");

  console.log("[screen-recorder] Composing final video...");
  if (start !== null || end !== null)
    console.log(`  Trim: ${start ?? 0}s - ${end ?? "end"}`);
  if (assFile) console.log(`  Subtitles: ${assFile}`);

  try {
    execSync(`"${ffmpeg}" ${ffmpegArgs.map((a) => `"${a}"`).join(" ")}`, {
      encoding: "utf-8",
      shell: true,
      cwd: workDir,
      timeout: 600000, // 10 minutes max
    });
  } catch (e) {
    const stderr = e.stderr || e.stdout || "";
    const tail = stderr.split("\n").slice(-10).join("\n");
    console.error(`[screen-recorder] FFmpeg error:\n${tail}`);
    // Clean up
    fs.rmSync(workDir, { recursive: true, force: true });
    process.exit(1);
  }

  if (fs.existsSync(tempOutput)) {
    // Ensure output directory exists
    fs.mkdirSync(path.dirname(path.resolve(output)), { recursive: true });
    fs.copyFileSync(tempOutput, output);
    const size = (fs.statSync(output).size / 1024 / 1024).toFixed(1);
    console.log("[screen-recorder] Compose complete");
    console.log(`  Output: ${path.resolve(output)}`);
    console.log(`  Size: ${size} MB`);
  } else {
    console.error("[screen-recorder] Output file not created");
  }

  // Clean up temp
  fs.rmSync(workDir, { recursive: true, force: true });
}

// ── CLI Entry ────────────────────────────────────────────
const [command, ...args] = process.argv.slice(2);

switch (command) {
  case "record":
    await cmdRecord(args);
    break;
  case "stop":
    cmdStop();
    break;
  case "info":
    cmdInfo();
    break;
  case "extract":
    cmdExtract(args);
    break;
  case "generate-ass":
    cmdGenerateAss(args);
    break;
  case "compose":
    cmdCompose(args);
    break;
  default:
    console.log(`screen_record.mjs - FFmpeg screen recording for Claude Code

Commands:
  record       Start desktop recording
               --output <dir>  Output directory (default: .)
               --name <name>   File prefix (default: screen)
               --framerate <n> FPS (default: 30)

  stop         Stop active recording gracefully

  info         Show recording state

  extract      Extract frames from video
               --input <video>     Source video file
               --output <dir>      Frame output directory
               --interval <sec>    Seconds between frames (default: 3)
               --max-frames <n>    Maximum frames (default: 100)

  generate-ass Generate ASS subtitle file
               --captions <json>   Captions JSON file
               --output <file>     Output .ass file
               --width <px>        Video width (default: 1920)
               --height <px>       Video height (default: 1080)

  compose      Trim + burn subtitles + output WebM
               --input <video>     Source video file
               --output <path>     Output .webm file
               --ass <file>        ASS subtitle file (optional)
               --start <sec>       Trim start (optional)
               --end <sec>         Trim end (optional)
`);
}
