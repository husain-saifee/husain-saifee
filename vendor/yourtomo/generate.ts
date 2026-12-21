// Living Arcade-Desk desk-cat generator (vendored from knowprasad/YourTomo, MIT).
// Zero dependencies — runs on Node 24+ natively or Node 22 via --experimental-strip-types.
// Public-only: never queries private repositories. Writes only pet-dark.svg, pet-light.svg, and pet-state.json.

import { mkdirSync, writeFileSync, readFileSync, existsSync } from "node:fs";
import { join, resolve } from "node:path";
import { fetchEvents, fetchRepos, fetchProfile, fetchOpenIssues, fetchCiStatus } from "./src/githubApi.ts";
import { fetchCalendar, fetchActivity } from "./src/graphApi.ts";
import { decide, applyForceState, greetingFor, ownerHour, currentStreak, isBirthday, lastPushedRepo, milestone, isWeekend, season, weeklyDigest } from "./src/state.ts";
import { buildSvg } from "./src/render.ts";

const USER = process.env.PET_USER || "husain-saifee";
const OUT_DIR = resolve(process.env.PET_OUTPUT_DIR || "assets");
const CONTACT = process.env.PET_CONTACT || "";
const ATTRIBUTION = ["1", "true", "yes"].includes((process.env.PET_ATTRIBUTION ?? "false").toLowerCase());

async function main(): Promise<void> {
    const token = process.env.GITHUB_TOKEN || process.env.PET_GITHUB_TOKEN;
    const [events, repos, profile] = await Promise.all([fetchEvents(USER), fetchRepos(USER), fetchProfile(USER)]);
    const [calendar, activity] = await Promise.all([fetchCalendar(token, USER), fetchActivity(token, USER)]);
    const ci = await fetchCiStatus(USER);
    const openIssues = await fetchOpenIssues(USER);
    const catName = process.env.PET_CAT_NAME || "";
    const now = new Date();

    let status = decide(events, {
        lastPush: activity?.lastPush ?? null,
        merged24h: activity?.merged24h ?? 0,
    }, ci, now, catName, {
        openIssues,
        hibernateUntil: process.env.PET_HIBERNATE_UNTIL || "",
    });
    status = applyForceState(status, process.env.PET_FORCE_STATE || "");

    // Milestone memory across scheduled runs.
    const statePath = join(OUT_DIR, "pet-state.json");
    let prev: { stars?: number; followers?: number } = {};
    try {
        if (existsSync(statePath)) prev = JSON.parse(readFileSync(statePath, "utf-8"));
    } catch { /* ignore corrupt state */ }
    const stars = repos.reduce((s: number, r: any) => s + (r.stargazers_count ?? 0), 0);
    const followers = profile?.followers ?? 0;
    const starMilestone = milestone(prev.stars, stars);
    const followerMilestone = milestone(prev.followers, followers);

    const streak = currentStreak(calendar?.days ?? null);
    const week = weeklyDigest(events, now);
    const labelExtra: string[] = [];
    if (week.merged > 0) {
        labelExtra.push(`${week.merged} ${week.merged === 1 ? "pr" : "prs"} merged`);
    }
    if (calendar && calendar.total > 0) {
        labelExtra.push(`${calendar.total} this year`);
    }
    if (starMilestone) labelExtra.push(`hit ${starMilestone} stars!`);
    if (followerMilestone) labelExtra.push(`hit ${followerMilestone} followers!`);

    const scene = {
        hackingOn: lastPushedRepo(events) ?? "",
        streakDays: streak,
        birthday: isBirthday(profile?.createdAt, now),
        hour: ownerHour(now),
        accent: process.env.PET_ACCENT || "",
        weekend: isWeekend(now),
        seasonal: season(now),
        touchGrass: streak >= 21,
        confetti: starMilestone !== null || followerMilestone !== null,
        labelExtra,
    };

    const rawName = (process.env.PET_NAME || process.env.PET_DISPLAY_NAME || profile?.name?.split(" ")[0] || "husain").trim().toLowerCase();
    const greeting = greetingFor(now, rawName);

    // If API completely failed and we already have SVGs on disk, preserve them rather than writing junk.
    if (!status.apiOk && events.length === 0 && !calendar && existsSync(join(OUT_DIR, "pet-dark.svg"))) {
        console.error("yourtomo: GitHub API unavailable; keeping existing pet SVGs.");
        return;
    }

    mkdirSync(OUT_DIR, { recursive: true });
    const outputs: Record<string, string> = {
        "pet-dark.svg": buildSvg(status.state, status.caption, "dark", greeting, CONTACT, ATTRIBUTION, scene),
        "pet-light.svg": buildSvg(status.state, status.caption, "light", greeting, CONTACT, ATTRIBUTION, scene),
    };
    for (const [file, svg] of Object.entries(outputs)) {
        writeFileSync(join(OUT_DIR, file), svg, "utf-8");
        console.log(`wrote ${join(OUT_DIR, file)} (${Buffer.byteLength(svg, "utf8")} bytes)`);
    }
    writeFileSync(statePath, JSON.stringify({ stars, followers }, null, 2) + "\n", "utf-8");
    console.log(`state=${status.state} | caption='${status.caption}' | hourIST=${scene.hour} | hackingOn=${scene.hackingOn} | calendar=${calendar?.total ?? "unavailable"}`);
}

main();
