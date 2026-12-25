# Guesses and open questions

The original server was never captured, so some server behaviour cannot be read from the client. This file lists
every rule we **guessed** (the client accepts it, but the original may have differed) and every **open question**.
Each entry says where the guess lives and what would confirm it. Code comments mark the same spots with `GUESS:`.

Add new entries here whenever a handler makes a choice the client does not dictate.

**Data first (user, 2026-10-14):** where the game's own data has a value, trust it over the wiki - the wiki mostly
records later changes. **Wiki check (2026-10-14):** every entry was checked against the KHUX Wiki and 2015-16 guides (sources below in
the rows; most describe EN 2016 or JP late 2015, not 1.0.1 itself). Marks: **[wiki: confirmed]**, **[wiki:
corrected, implemented]**, **[conflict]** (the wiki disagrees with the user - the user's account is kept until
settled). Rows without a mark are not documented anywhere reachable.

## Coliseum (`src/colosseum.py`, handlers 114-118, 127/128)

| # | Guess | Where | How to confirm |
|---|---|---|---|
| C1 | **[wiki: confirmed]** One row normally: the next round of the current tier ("You cannot go back to the previous round"); several rows only after a skip (C9). | `colosseum.next_stage` | luckykhuxguide.tumblr.com/post/145249009485 |
| C2 | **[wiki: corrected, implemented]** Seasons are monthly ("resets on the 1st of every month"). The master seasons are dated 2015-16, so the season served rotates by calendar month through the 11 with stage maps; progress is a new record each month. GUESS: the rotation (the client still shows the master dates). | `colosseum.current_season`, `month_key` | khuxwiki.com/wiki/Coliseum_Quests |
| C3 | **[wiki: confirmed]** Coins per round on every clear, plus a tier reward when the tier is finished. Amounts come from the master data. | `colosseum.clear`, handler 118 | khuxwiki.com/wiki/Coliseum_Quests/April_2016 |
| C4 | **[wiki: confirmed]** The last tier has 999 rounds (endless). | `colosseum.clear` | khux-guides.tumblr.com/post/130271693276 |
| C5 | Lux from a Coliseum clear is added like a quest's (`lux` in the request). | handler 118 | The original may not have counted it toward rank. |
| C6 | AP is not deducted (`useAp` is shown, but AP is ignored server-wide). | handler 116 | Server-wide decision (free to play). |
| C7 | Ranking order **[wiki: confirmed, implemented]**: tier, then round, then the earliest to get there; only this server's players; "Own" = 5 places around you. Monthly ranking rewards (1-1000 / 1001-10000 / 10001-50000 in EN Apr 2016) are not handed out yet (RK4). | `_colosseum_ranking` | luckykhuxguide.tumblr.com/post/145249009485 |
| C8 | `colosseumInfo.status` 1 = open (2 shows "This event is unavailable."). Other values unknown. | `colosseum.STATUS_OPEN` | Client code only distinguishes 1 and 2. |
| C9 | **[data: settled, implemented]** Skip: a one-turn win unlocks the tier's `excellentUnlockCount` further rounds of the *active season* (the client shows that same number in the one-turn effect, StageDirection::all1turn_start). Per season: season 2 (Aug 2015) is a flat 10 (the user's memory), Sep/Oct 2015 18/15/9/6/3/3, season 1 18/18/16/14/9/7/4/3/3/3, later seasons their own lists; guides agree ("the least you can skip is 3"). `/colosseum` lists the unlocked rounds (tutorial popup 25); clearing round k credits every round up to k with coins and locks the rest. | `colosseum.clear` | client code; khux-guides 2015-10-01; luckykhuxguide.tumblr.com/post/145249009485 |
| C10 | **[user: settled, implemented]** A skip carries into the next tier at the offset (from round 15 of a 20-round tier, a skip of 10 opens 16-20 and the next tier's 1-5). Every round credited pays its own tier's coins; every tier finished on the way pays its tier reward once. Not yet seen in the client (a list spanning two tiers). | `colosseum.clear`, `_positions` | user |

## Quests and rewards (`src/handlers.py`, `src/stagemap.py`)

| # | Guess | Where | How to confirm |
|---|---|---|---|
| Q1 | Chest and enemy drop odds are out of 100000, one cumulative roll per chest / symbol. | `stagemap.roll_stage` | User's memory of drop rates. |
| Q2 | `StageClear::Reward.rewardkind` 1 = first clear, 2 = mission. The client never reads it back, so any int works. | handler 106 | Not observable; harmless. |
| Q3 | **[implemented]** A continue costs misc 113 = 100 Jewels: the data's price block 111-114 (medal box, AP, continue, union change; 111/112/114 confirmed by client code), matching the wiki's 100. | handler 105 | khuxwiki.com/wiki/Talk:Shop |
| Q4 | **[source, implemented]** First clear of every 5th story quest: 150 Jewels + 10,000 munny to the present box (khux-guides 2015-09; the story maps have no jewel chests, so it was server-side). Existing accounts were backfilled once. | `data/campaigns.json` (quest_bonus), handler 106 | khux-guides.tumblr.com/post/129025106101 |
| Q5 | Treasure guide (tutorialMisc 17 / widget 103) is suppressed with popupFlag bit 16: with our maps it would soft-lock. | popup flags | Whether 1.0.1's launch maps had a chest in quest 1060 area 1. |

## Raids (`src/raid.py`, handlers 107-113)

| # | Guess | Where | How to confirm |
|---|---|---|---|
| R1 | **[wiki: confirmed, implemented]** A boss appears after ~70-76 defeated enemies (we roll 68-82 per cycle; "account-specific"); story quests 24, 66, 102, 183, 200, 230, 660, 715 always bring one (on first clear); quest 3 and the Coliseum never do. A type-6 raid campaign divides the count. | `raid.kills_threshold`, `ALWAYS/NEVER_SPAWN_QUESTS`, handler 106 | khuxwiki.com/wiki/Talk:Raid_Boss, luckykhuxguide 145041684770 |
| R4 | **[wiki: confirmed]** Shared with the discoverer's party (help alerts also reached some union members - not modelled); Victory to all, MVP to top damage and the host, All Points Defeated to all; boss level +1 per defeat of your own boss, reset on the 1st. **Time limit 10 minutes** (Omega 20): `bossUpTime` is in minutes (implemented; was read as hours). | `raid.py` | khuxwiki.com/wiki/Raid_Boss |
| R2 | **[client: settled, implemented]** `raidTimeStatus` (RaidClear::TimeStatus, BattleResultDialog::openRaidResult): 1 = ended in time (boss up, or beaten by you), 2 = "The Raid Boss has escaped.", 3/4 = "A party member defeated the Raid Boss!", 5 = "No available Raid Boss." (Was 2 for a defeat: the user saw "ran away".) | handler 113 | client code |
| R3 | misc 200 (3000) is not a raid gauge (the client never reads it); probably a server-only parameter. | notes only | - |
| R5 | **[implemented]** Omega bosses (raidEnemy.rare 2; the client draws Raid_Rare_Pop, 20-minute limit from rareBossUpTime). The client never reads rareUpType/Arg, so the spawn rule is ours: type 3 = the Omega replaces a discovery once the player has defeated the trigger boss `rareUpTypeArg` times this month since their last Omega (10000 on early settings = never); type 2 = 1-in-arg chance; type 1 = always; settings whose Omega is the boss itself never switch. Wiki (khwiki): "chance of appearing if the initial Raid Boss is defeated quickly enough" - an alternative reading, not used. Data: early-quest settings (x000, about 750 stages) never give one; the first Ω-capable story quests are 132 (Behemoth Ω), 161 (Guard Armor Ω), 191 (Darkside Ω), 222, 302, 351. Event Ω (e.g. Fortress Crab Ω, Aug 2016) and event raid bosses (raidSetting ids are dates: 151022000 Hocus Pocus, 151214000 Jack in the Box, 160101000...) belong to event stages (stageKind 2), parked with events. Open: whether 1.0.1-era story already had Ω (the client fully supports them; no dated source). | `raid.omega_due`, handler 106 | khwiki.com/Raid_Boss, luckykhuxguide 145041684770 |
| R6 | No cap on raid participants and no help for union members outside the party (sources mention neither a cap nor how union help was chosen; Support Alerts went to the party). | `raid.visible` | luckykhuxguide 145041684770 |
| R7 | Raid-event quests ("Lure a ..." and the stages of eventType 2 events, e.g. "Raid Level: Legendary!") always bring their boss when cleared (unless the player already has one up); a "... Ω" lure brings the Omega. | `events.is_lure_stage`, handler 106 | - |

## Daily loop and menus (`src/handlers.py`, 15 / 45 / 60 / 66 / 67)

| # | Guess | Where | How to confirm |
|---|---|---|---|
| L1 | **[settled: user]** The daily reset is 12:00 in the server's local time (the wiki's "11:00 UTC" was the EN server's own clock). | `_bonus_day` | user |
| W1 | **[settled: user, old videos + 2016 guides]** The 5-day login bonus (bonusType 1: 50/50/100/100/200 Jewels) repeats after day 5: 500 per cycle, six cycles = the 3000 Jewels a month the user remembered. Each new day (12:00 server time) gives the next day of the cycle. | handler 60 | user; levelwinner.com, touchtapplay.com (Apr 2016) |
| L2 | **[overturned by O7, implemented]** The 5-day cycle is a streak: a missed day restarts it at day 1 (user, 2026-10-14). The monthly 3000 Jewels the user remembered is this bonus (6 x 500), not daily missions; daily/weekly missions and the weekly pass are later features (4.3.1 client; khuxwiki Mission / Shop). | handler 60 | old videos |
| L3 | Login bonus rewards go to the present box (the response carries no user data). | handler 60 | Memories: did bonus Jewels arrive in the present box? |
| L4 | `total` sends the milestone reached today, else the next one (display). Milestones are granted once, on their day. | handler 60 | Footage of the login bonus screen. |
| L5 | Special bonuses (bonusType 3 "Newcomer Campaign", 4 events) are date-gated by their 2015-16 dates, so none is active. The server sends (and grants once a day) the specials whose window holds its clock (`KHUX_EVENT_NOW` inside a window shows the client's "memory" panel). Could be re-dated later. | handler 60 | Decide later. |
| M1 | **[data, implemented]** New accounts start with a 50-medal box: misc 102 = 50 sits with the box step (103 = 5) and cap (104 = 500); a 2016 report also says 50. Existing saves keep their size. | `models.User.max_medal` | data; GameFAQs 2016 (search summary) |
| P1 | **[wiki: confirmed]** AP refill = 100 Jewels (and fills the special gauges). | handler 67 | khuxwiki.com/wiki/Talk:Shop |
| A1 | **[wiki: confirmed]** The Album shows every medal obtained on the account. | `state.add_medal`, handler 15 | khuxwiki.com/wiki/Album |
| A2 | `allMedalCount` = number of medal master rows. | handler 15 | The client never computes it. |
| S1 | The support medal picked in the medal popup is the one other players see; without a pick, deck slot 1. | `_support_medal` | - |
| S2 | **[source + user, implemented]** Support list (102): up to 10 players: party members first, then your Union by closest player level (Lux rank; GameFAQs 2016: "based on your player level and the level of the other friends... only medals from players in your own Union"), ties by player id so the same people recur; other Unions only fill the list when yours has too few. Each lends their chosen support medal (45). Sora only when no other player exists. | handler 102 | gamefaqs.gamespot.com/boards/158979-kingdom-hearts-unchained-x/74255411 |
| M2 | **[client + guides: settled, implemented]** Evolving (54) resets the medal to LV 1, EXP 0 of its new cap (the Evolve screen previews LV 1/<new max>; khux-guides 2015 "Medal evolution"). Evolve is only possible at max level (client rule). | handler 54 | khux-guides.tumblr.com/post/129291918121 |

## Parties and rankings (`src/party.py`, handlers 69, 74-98, 119-129, 139)

From the client (not guesses): max 30 members (hard-coded), 5 open requests per player, 30 invitations per party, requests/invitations expire after 72 hours (screen texts), agreeType 1 not accepting / 2 approval / 3 auto-join, party rank tiers 1 Diamond .. 5 Bronze, first party joined gives misc 117 (100) Jewels, union change costs misc 114 (100) and is refused in a party, `rankingStatus` 2 = rows shown. From the user: the leader is "absent" (takeover allowed) after 7 days with no login or no contribution to the party (we count Lux earned for it).

| # | Guess | Where | How to confirm |
|---|---|---|---|
| PT2 | At most misc 802 (10) admins. | `party.max_admins` | - |
| PT4 | Creating a party is free (neither request nor response carries Jewels). | handler 74 | Memories. |
| PT6 | `failedStatus` 1 = party full / closed, 2 = too many requests (the client only checks != 0). | `party.apply/offer` | - |
| PT7 | **[wiki: corrected, implemented]** Moderators (admins) may invite, accept requests, expel, promote other members to moderator, and edit name / play style / approval / message; only the leader hands over leadership; a leader must hand over before changing union (the client refuses union changes in a party). Leaving leader -> an admin, else the longest member (GUESS). | `party.py`, handlers 75, 86-91 | chiunion.tumblr.com/post/142729520571 |
| PT9 | Party login (77) grants nothing (no reward fields). | handler 77 | - |
| PT13 | 92 `earnLuxRank`: the client sends the five Lux buttons reversed (button 1 -> class 5 ... 5 -> 1, settled by the spec agent). Classes are Lux earned this week: 1 = 0-999, 2 = 1,000-4,999, 3 = 5,000-19,999, 4 = 20,000-49,999, 5 = 50,000+ (so the first button = the top earners); 0 = any. The brackets and which end button 1 is are ours (the button texts are TextData 1038000xx, unread). | `INVITE_LUX_CLASSES` | Read the button texts with the emulator. |
| PT12 | **[implemented 2026-12-25]** Player search (92) lists players without a party matching the filter popup: `level` index 1..4 = player level 1-30 / 31-60 / 61-100 / 101+ (0 = any; the buckets are ours), `playTimezones` = one slot matched against the player's play style (38), `playFrequently` 0 = any else equal. `earnLuxRank` (a Lux-rank class) is not applied: its classes are unknown. | handler 92, `INVITE_LEVEL_BUCKETS` | The original buckets. |
| PT13 | Only the order is documented (Diamond > Platinum > Gold > Silver > Bronze); the thresholds (top 5/15/35/65%) are ours. Individual S/A/B/C ranks came from the previous week's Lux place (~top 1000 / 10000 / 20000 / 100000). | `party.party_rank` | khux-guides 153222872056; chiunion 137052050876 |
| RK1 | **[settled: user]** Ranking weeks turn over at 08:00 server local time on the server's default weekday (Monday; `KHUX_WEEK_START` 0-6 overrides), months at 08:00 on the 1st. | `party.week_start`, `month_start` | user |
| RK2 | Rankings list only this server's players; "Own" shows the 5 places around you. | ranking handlers | - |
| RK3 | Party Lux = the Lux its members earned while in it, this week. Union Lux likewise. | `party.lux_since` | - |
| RK4 | **[implemented]** Ranking periods close and pay (ranking.py): Lux = category 5 weekly (union-aware), Party = 3 weekly, Coliseum = 4 monthly. 56 raises a flag per pending result; 130 delivers only announced results and grants exactly the reward row the client picks (its own rule from the ranking / rankingReward masters); paid once. Only participants (Lux > 0 / a Coliseum record) get a result. | `ranking.py`, handlers 56, 130 | data + client code |
| RK5 | **[implemented]** Every ranking period has its own master `ranking` row (rankingId = category x 1000000 + period number, 2025-2035, appended at load): the period's dates (sent as UTC) and the reward fields of the category's 2015-16 row in rotation. Popups and ranking screens show the real week/month. Changing KHUX_WEEK_START or the server time zone changes the rows: bump master_rev. | `ranking.dated_rows`, `ranking_id_for` | - |
| RK6 | The old Lux weekly / monthly rankings (categories 1, 2: flags rankingLuxWeekly / Monthly, actions 119-122) are not run - the 1.0.1 UI has no tab for them. Party results go to players who earned Lux for the party in the period. | `ranking.py` | - |
| RK7 | Union parade (129): all 5 unions are always listed (the client indexes name_1..name_5 unchecked) and every union has a top ranker; a union nobody played for gets a placeholder ("---", starting avatar, 0 Lux). | handler 129 `_parade_placeholder` | client code (crashes without them) |
| RK8 | **[user: corrected, implemented]** The union parade (129, shown at startup whenever its list is non-empty) shows LAST week's final standings, once per player per week (the first start after the weekly rollover); empty afterwards or when nobody earned Lux last week. | handler 129 (`parade_seen`) | user: it must not pop up every boot |
| U1 | **[wiki: confirmed, implemented]** 100 Jewels every time (no free first change documented); the week's Lux is wiped ("will be reset to zero and not count towards the week's rankings"); a cooldown before joining a new party (length unknown, not modelled). | handler 69 | chiunion.tumblr.com/post/142551110401 |

## Events and Special Quests (`src/events.py`, handlers 101 / 56, served evStage)

The client never checks event dates, weekdays or time slots; it shows whatever 101 returns. Every rule below is ours. What runs is data: `data/campaigns.json` (extra events, login gifts, daily login rewards, quest bonuses, disabled evStage / evCampaign rows), loaded at startup; edit it to change the schedule.

| # | Guess | Where | How to confirm |
|---|---|---|---|
| E1 | Dated events (evStage rows from the 1.1.3 dump, 2016) replay every year on their original month/day, opening 08:00 server time for their original length. Permanent rows (endTime 2037): Special Quests on their weekday flags, Proud Quests every day. | `events.window` | - |
| E2 | 2015-16 events with stages but no evStage row get hand-made rows (ids 9001+): Trick or Treat 10-22, Christmas + Lure a Jack in the Box 12-14, New Year's 01-01, Valentine's 02-08 (dates from their event raid settings, e.g. 151022000), Storming Sheep 01-15 (no date source); all 14 days, plain quest lists (eventType 3), category 2. Not yet: Squashing Shadows, Lure a Fortress Crab, the unnamed 61310 set, Jewel Jam / Daily Challenges (2016). | `data/campaigns.json` (kind event) | user's memory / old videos |
| E3 | Time-slot Special Quests (groupPattern 1000-1011, validMinute 30/60; the evGroupPattern table is lost): each pattern opens once a day at a fixed server hour (`SLOT_HOURS`), for everyone (no player groups). All-zero weekday flags = every day. | `events.SLOT_HOURS` | - |
| E4 | The Special Quest day turns over at the daily reset (12:00 server time). | `events._server_day` | - |
| E5 | Permanent rows that started after 2015 (2016 Daily Challenges, Moogle O' Glory, Lady Luck) are off (1.0.1 era). Category 4 (High Score, needs 1.1.3 score rewards) is never run. | `data/campaigns.json` disabledEventStageIds / disabledCampaignIds | - |
| E6 | Banners: the original images (cache.sqex-bridge.jp) are gone; the server draws them (event 640x140, gacha 940x136: name on a gradient). | `events.draw_banner`, `/event/banner`, `/banner/gacha` | replace with archived art if found |
| E7 | Campaigns (131 `campaigns`, evCampaign) follow the event schedule (E1, E3, E5); rows dated before the launch (2015-09-01) are test rows and never run. A campaign covers its stageId list, else stageType 1 = story, 2/3 = event stages, others = all. The server applies type 6 (raid encounter: fewer kills needed) and type 8 (Omega encounter, 200000 = 100%); the client applies AP / Lux itself; medal drop (type 1) multiplies the odds of medal slots in the server's drop roll. | `events.campaign_*`, handlers 131 / 106 | - |
| E8 | Limited boards (sphere openId 3: event boards type 4, raid boards type 5, limited Avatar / Coliseum boards) open and close on the same yearly replay as events (`events.replay_window`); a closed board is removed (progress lost) and granted fresh next year; boards every player gets from initItem never close. Event / raid coins carry over between events. | `state.board_available`, `close_spheres`, handlers 9 / 57 | - |
| E9 | **[client: settled, implemented]** Only events whose every quest has its map in the client's archive are offered (data/stage_files.json, tools/stage_files.py): the 2016 events' maps (500xxx, 61710, 580010, the Trials 63810+) came in event packs (evResource) that we don't have, and opening such an event crashes (SceneUtil::setBossTypeImage reads stage/mappoi_stg<id>.bin unchecked). This leaves the 2015 events, Special Quests and Proud Quests; 2016 events + their boards wait for the packs (maybe in the 4.4.0 assets). | `events.playable` | - |
| E10 | Dated login gifts (present box, replayed yearly, once per window; Start Dash once per day): Start Dash 50 Jewels/login (09-03..13), 2000 Jewels + Timeless River Mickey 5* (11-18..23), KH II King Mickey + Minnie 3* (12-04..13; rarity guessed), KH Aerith 5* (12-20..27; dates guessed), Sora & Donald & Goofy 6* (03-28..04-03; the 5* 'Sora & Friends' has no row), HD Aqua 5* (06-16..23, global). | `data/campaigns.json` (login_gift / daily_login), handler 59 | 4gamer / khuxwiki HD Aqua / chiunion 2016-06-16 |

## Party chat (`src/chat.py`, action 5)

| # | Guess | Where | How to confirm |
|---|---|---|---|
| CH1 | Every player owns every valid stamp (the starting set and the `require` 1/2/3 rule are unknown). | `chat.stamp_ids` | - |
| CH2 | **[client: settled]** Chat times (createAt) are Japan time (UTC+9): the client shows them minus 9 h plus the device offset. Game API times are UTC. | `chat._fmt` | seen in the exe |
| CH3 | The chat service is ours: chatId = party id, one room per party, tagName "t_<userId>", token = userId + HMAC (KHUX_CHAT_SECRET). Reports are only logged. No system messages (join / leave markers) are sent. | `chat.py` | - |

## Purchases and the VIP pass (handlers 7, 72, 73; `events.active`)

| # | Guess | Where | How to confirm |
|---|---|---|---|
| V1 | A weekly benefit (VIP pass, shop row 30 `gp.khuxww.jewel1700`, benefitId 100, benefitResetWeek "Sunday") ends at the weekly reset the shop text promises: "until Sun. 23:59 (PDT)" = Monday 06:59:59 UTC. | `_benefit_end` | - |
| V2 | **[user: implemented]** Every purchase succeeds for free (the host's fake Google Play store always buys; 72/73 grant it): number + bonus Jewels as FREE Jewels, the row's benefit, skip tickets kept in state, sent as userPoint.stageSkipTicket and spent by a stageSkip 1 /stage/start (2026-10-22). Repeat purchases allowed. May need limits later for the economy. | handlers 72 / 73, `recomp/host/jni.c` GooglePlayManager | - |
| V3 | Special Quests not on today's schedule but covered by their benefit (benefitId + benefit<Day>) are listed: isLock 1 (locked teaser; tap opens the VIP offer) without the benefit, 2 (playable) with it. Munny Madness (1101) is VIP-only (no weekday). | `events.active` | - |
| T1 | **[client: settled]** /tutorial/status isFinished must be 1 after the tutorial (phase 995): with 0 the battle Continue dialog offered the tutorial's free revive ("During the tutorial, you can continue without spending Jewels") at level 102. | handlers 64 / 65 | client code (StageUI::openContinueDialog) |
| T2 | The tutorial draw (guide "Spend Jewels and get powerful Medals", phase 200) is drawMedalType 10 (drawType 5): 1 medal (KH II King Mickey) for 300 Jewels, paid from the 300 starting Jewels (our default; misc 116 = 300 may be it - misc 100 is the Lux rank cap, not Jewels). Row 11 (drawType 5, 3000 Jewels for 10) is the other candidate; with it a new player cannot afford the draw, because the client checks the balance before drawing. | handlers 70 / 71 | 1.1.3 drawMedalType, client (DrawScrollView::hasMagicStone) |
| T3 | **[client: settled]** An invited player skips the Union choice (progression 6) and clears the tutorial from progression 5; tutorial clear (63) sets progression 6, or every later login replays SceneUnionRegister. | handler 63 | emulator test 2026-10-14 |

## Serial and invitation codes (handlers 31-33, 62/63)

| # | Guess | Where | How to confirm |
|---|---|---|---|
| SC1 | The serial code strings are ours (`data/serialcodes.json`: KHUXLAUNCH -> 1000, FAMITSUAPP -> 1001, KEYLINKAGE -> 1002); the master has rewards but no codes. Test rows 1003/1008-1010 unmapped. One use per player per reward. | `data/serialcodes.json`, handler 31 | - |
| SC2 | The master's 2015 dates are ignored (the list still shows them as "Expiration Date"); rewards go to the present box (the client's own text says so). | handlers 31/32 | - |
| IC1 | An invitation code (8 characters, ours) is redeemed at tutorial step 2; both players get misc 115 (300) Jewels in the present box (text "You'll both get %d Jewels"); the invitee joins the inviter's party when it has room (else firstReward 0, "Unable to join") and takes the inviter's union. | handlers 33, 62, 63 | - |
| IC2 | The inviter is paid for at most 10 invitees (`INVITE_CAP`); the client shows invited / (invited + remaining). misc 116 (300) is never read. | `INVITE_CAP` | - |

## Other

| # | Guess | Where | How to confirm |
|---|---|---|---|
| O1 | Rank-up gives `player.luxMedal` as Avatar Coins and refills AP (from the popup texts). | handlers (lux rank) | Seen working in game; the amounts come from master data. |
| O2 | `userSphere.notChargedSphereBoardIds` is always empty (no reader found in 1.0.1). | `_user_sphere` | - |
| O3 | **[superseded by RK4]** `/ranking/reward/check` (130) pays the closed ranking periods. | handler 130 | - |
| O4 | **[superseded by E7]** Campaign multipliers come from the running evCampaign rows. | `_campaign_power` | - |
| O5 | **[implemented 2026-12-25]** `users.mvp_count` counts the raids where the player was the top damage dealer (when the reward is handed out, 109/110). `userDetail.mvpCount` sends it. | `_raid_rewards`, `_user_detail` | - |
| O6 | `userDetail.lastPlay*SphereBoardId` are always 0, so the Avatar Board select never reopens the last board. | `_user_detail` | Store the last board per type on 42/57. |
| O7 | **[settled: user, implemented]** `user.continueLoginCount` = the login streak kept by the login bonus (60). | `_user_obj`, handler 60 | - |
| O8 | **[implemented]** Supporters: party mates flagged `isParty` and listed first; the owner of a borrowed medal earns 10 Friend Points from a party member, 5 from anyone else (JP before 1.20); keybladeId = the owner's favourite keyblade; `earnLuxRank` 0. | `_supporter`, `_chosen_supporters` | - |
| O9 | **[settled]** Medal box starts at 50 (misc 102, M1) everywhere. | models, `_max_medal` | - |
| O10 | **[implemented 2026-12-25]** `/system/coppa` (24) reads misc 116 / 900-907 from the misc table, except 906 (the last year of the birthday list, 2016 in the data), sent as the current year so today's players can pick their real year. 907 **non-zero skips the birthday screen, 0 shows it** (client: SceneBirthRegister; settled by the spec agent, round 2). The data's 30 is served, so new accounts skip it as the original build did and their age stays unknown (20); `KHUX_MISC_907=0` shows it. Whether to show it is the user's call. | handler 24 | - |
| O11 | **[implemented]** `versionRes` defaults to 1, so a fresh install downloads misc.mp4/png; `KHUX_VERSION_RES` overrides it. | `build_ret` | - |
| O12 | **[implemented]** A quest or raid left open (app closed) is offered back at boot (`stageResumption` 1 / 2); it restarts from the beginning (web research O12). | `_stage_resumption` | - |
| O13 | `userDetail.luxGetRatio` is always 100 (`users.lux_get_ratio` unused). | `_user_detail` | Find a reader / a source for other values. |
| O14 | Notification options (137/138: AP, help, event) start off for a new account; the original default is unknown. | handler 137 | User's memory. |
| O15 | **[implemented]** `ret.isNewDayPeriod` is 1 on every non-login reply once the login-bonus day (12:00 server time) changed since the player's latest login (the client is sticky until the next 59 and returns to the title on a calm screen); never on 59 / 61; not during the tutorial. | `new_day_pending`, app.py | client code (APIManager::onRespond) |
| F1 | Fusion: the x medalMisc 123 (25%) Munny discount applies when the base medal is at its max level (the client compares the base level with a value the decompile shows only as a stack slot right after reading medal.maxLv). | `_fusion_cost` | Fuse onto a max-level medal and compare the client's preview. |
| F2 | Fusion: the special-attack gain per component is its UserMedalData+80 + 1, taken to be burstUpperNumber + 1 (its special-attack level); the total is capped at burst.maxEnhanceCount. | `_burst_up` | Fuse a copy with a raised special attack and compare the client's preview. |

| P2 | UserPoint / UserStone values are int32 on the client: money, Jewels, Friend / Raid points and every coin are capped at 999,999,999 (the counters' 9 digits) at the User model. | `models.User._cap_points` | The original cap (misc 118 / 124 are candidates). |
| B1 | A reward medal that does not fit the medal box (maxMedal) goes to the present box ("Medal Box Full") instead of past the cap; draws are not affected (the client refuses a draw with a full box). | `_grant` | - |
| B2 | Reward type 12 (Avatar Board unlock) gives the board, bought; type 24 (stamp) gives nothing because every stamp is owned already (CH1). Neither occurs in today's data. | `_grant` | - |

## Skills (`src/state.py` skills section, handlers 11 / 46 / 50 / 53 / 55 and every reply with medals)

Client facts (from the spec agent): a skill always sits on a medal (`Skill.userMedalId` and `Medal.userSkills`, at
most 2); the client rolls the triggers and applies the effects; the medal detail shows LV, an EXP bar from the
skillExp curve and the trigger %. Rewards carry `skillType` 1 none / 2 random / 3 fixed (`skillId`, `skillLv`).

| # | Guess | Where | How to confirm |
|---|---|---|---|
| SK1 | A "random skill" (skillType 2: 931 stage / chest reward slots) is a random rank-1 skill (Attack Boost I, Poison, Paralysis, Sleep, Defense Boost I, Attack Boost All I) at Lv 1, only on medals with `skillSlot` >= 1. A fixed skill named by the data always fits one slot (the Avatar Board Scrooge carriers have `skillSlot` 0). | `state.assign_skill`, `random_skill_id` | Old drop screenshots (skill level / kind on dropped medals). |
| SK2 | 50 (not sent by 1.0.1): a skill sells for 100 Munny per level (the skill master has no price). | `SKILL_SELL_PER_LV` | Later-version data. |
| SK3 | 55 (not sent by 1.0.1): only components of the base's `categoryEvolve` are used; each adds its own EXP + 100; costs 100 Munny x components x the base's level; EXP capped at the max level. | `handle_skill_evolve` | Later-version data. |
| SK4 | 53 overwrite: rolled with the rate the fusion screen shows (medalMisc 121..122 by level, same `categoryEvolve` as the first component's skill, x evCampaign type 16, capped at 100%). Success: the base's old skill is removed and it gets the first component's skill (same skill id and EXP, a new record). Failure or overwrite off: the base keeps its own. Either way the components' skills are consumed. A same-skill overwrite does not merge levels or EXP. | `_overwrite_rate`, handler 53 | Fusion videos with a skill overwrite. |
| SK5 | 49 medal sell deletes the sold medals' skills on the server and sends `userSkills: []` (the client upserts 49's list and 1.0.1 has no skill inventory). The cached record stays on the client until the next 11. | handler 49, `state.remove_medals` | - |
| SK6 | 53: the fusion screen offers the overwrite (with its rate) whenever component 1 has a skill, also onto a `skillSlot` 0 base; the client is the authority, so a successful roll gives such a base its one skill. | handler 53 | - |
| F3 | 53 `enhanceEffect`: 3 "Wonderful" (x medalMisc 119 = x2 EXP) 3% of fusions, 2 "Great" (x medalMisc 118 = x1.5) 10%, else 1 (plain). The multipliers are the unread medalMisc values; the odds are ours. Counted as medalEnhanceGreatSuccess / BigSuccess / Success. | `ENHANCE_ODDS`, handler 53 | Old fusion videos (how often Great / Wonderful showed). |

## Profile record (`state.user_record`, handler 4)

| # | Guess | Where | How to confirm |
|---|---|---|---|
| RC1 | The six Album counters: `medal.darklight` 1 = light (hikari), 2 = dark (yami); `attribute` 1 Power, 2 Speed, 3 Magic. | `state._ZUKAN` | Compare with a profile screenshot. |
| RC2 | Counters start when this build first touches a save: getMedal / getStarN / stageClear / challengeClear are seeded from the current state; money, sales, fusions and drops count from then on. login = the login-bonus total days, continueLogin = the streak, getLux = total Lux, openAllSphere / openGrid from the boards. raiseDraw counts purchases (not medals); getMaterial counts materials from quests and rewards. | `state._record`, handlers | - |
| RC3 | `userRanking.rank` on the profile = place by total Lux among this server's players (0 = no Lux yet). | `_lux_place` | - |

## Account link and avatar link (`src/link.py`, handlers 56 / 132-136 / 139-143)

| # | Guess | Where | How to confirm |
|---|---|---|---|
| LK1 | Facebook only. The accessToken cannot be verified, so it is an opaque credential: its SHA-256 is stored, `linkPlatformId` = "fb" + its first 16 hex digits. A real Facebook token changes per login, so a take-over (143) needs the very token that was linked. 143 moves the linked account onto the calling device UUID; the caller's own account keeps its data with no device. Buttons hidden (functionFlags 0x200 / 0x10 off). | `link.link`, `link.take_over` | - (no Facebook on a private server) |
| LK2 | Avatar link: A issues a number (133, stable once issued), B enters it (134): both paired. 136 sends srcAccept = destAccept = paired, so the "one side confirmed" branch (104700011) never shows. 135 unpairs both. Button hidden (functionFlags 0x08 off). | `link.sync_status` | - (the KHchi side is gone) |
| LK3 | Avatar link rewards: both players get the items of the `avatar_link` campaign in `data/campaigns.json` (empty: the original avatar items are unknown) and MyPage's "linkage avatar" popup once (56 `isChangeCoordinate` 1). The outfit itself is not changed. | `events.avatar_link_rewards`, handler 134 | - |

## Birthday and payment info (handlers 8 / 22 / 24 / 40 / 62 / 73)

| # | Guess | Where | How to confirm |
|---|---|---|---|
| BD1 | The birthday (62 step 1 "YYYY-MM-01 00:00:00", or 40 year / month) is stored as "YYYY-MM" (`users.birthday`). Age = years since, minus one before the birth month (the day is not asked). Unknown birthday = age misc 902 (20, adult). paymentInfo: cesaLimitAge = age, billed 0 (purchases are free), remaining = misc 903 under misc 901, misc 904 under misc 902, else 0 (display only). 8 answers MMDD with day 01. | `_age`, `_payment_info` | - |

## Raids, quests, draws (2026-12-25 additions)

| # | Guess | Where | How to confirm |
|---|---|---|---|
| R8 | 113 `reliefFlag` 1 (the client then sends 35) on the player's own boss when it survived the fight, once per boss. 35 posts "I need help with my Raid Boss!" in the party chat as the player (no push service). | handler 113 / 35 | Old raid videos (how often the help push was offered). |
| R9 | 112 `vitalsLog`: the other players who hit this boss (up to 6, most damage first), `damage` = their total damage on it, `keybladeId` = their favourite keyblade (styles the helper avatar). Client (spec agent, round 2): damage is only a floating number, the boss HP comes from `raid.parts`; `partsId` is not read for attackers (1 is sent). `partsLog` / `players` stay empty. | `_raid_helpers` | - |
| R10 | 112 / 116 `campaigns` = the running evCampaign ids covering the boss's / round's stage, as 103 does (E7 rule). | `_stage_campaigns` | - |
| Q11 | 103 `userRandomEnemies`: each random-team id of the map (team record +0x1C, non-zero) is left out with 50% chance, never all of them, never 0. `stage_maps.json` has no team ids yet (tools/extract_stage_maps.py skips team records), so the list is empty and every team appears. If several teams share an id, listing it once removes them all while the enemies-left count drops by one: when ids are extracted, list a shared id once per team (R2-3). | `stagemap.dropped_random_teams` | Re-extract the maps with team ids; compare spawns with old videos. |
| C11 | Coliseum chests: 116 rolls the round's map chests like 103 (`userTreasures`: the client shows a chest's prize from it by uniqueTreasureId). 118 never says which chests were opened (its request is isSkip, enemyDeadNumber, mimicDeadNumber, maximumDamage, userKeybladeId, burst, lux, rank, stageCount, stageId), so **every chest rolled at 116 is paid when 118 names the pending round (same stageId and stageCount), whatever its isSkip** (prizes fixed at the round's start, paid at its clear, as the original server would have had to). isSkip is the one-turn-win flag of a fully fought round: skipped rounds send no 116 / 118, and leaving mid-round sends a retire, so every 118 is a played round (client, spec agent review 2). Medals, materials, Munny and coins are paid; the in-battle pickups (8 / 9) and Lux (in 118's `lux`) are not. A 118 naming another round, a retire (117) or a second clear pays none; a resend of the same clear is answered from the stored reply. Today no Coliseum stage (2015xxxx ids) is in `stage_maps.json` (the extractor reads 5-digit story maps), so the chests are empty. | handlers 116 / 117 / 118, `_grant_drops(all_treasures)` | Extract the Coliseum maps; old videos of Coliseum chest prizes. |
| E11 | **[implemented 2026-12-25]** evResource rows still current (endTime later than now minus 2 days, for device clocks) without a pack in `<KHUX_DATA_DIR>/R` are served with `validResource` 0 (the client asks 27 from its cached master and skips those rows before reading dates). Ended rows (all of today's, 2016) are untouched, so the table stays as revision 55 served it. When a current row is changed the server logs an error asking to bump MASTER_REV; it does not bump it itself. 27 refuses a missing id (sessionTO) only as the last resort. | `master.py` guard, handler 27 | - |
| G1 | Draw day limits and bonus medals are optional banner keys (`dayLimit`, `bonus {addType, medalIds}` in `data/banners.json`); no banner uses them today. The limit counts per server day (12:00). | `gacha.day_limit`, `gacha.bonus`, handlers 70 / 71 | - |
| AC1 | Album challenge status 0 open / 1 achieved / 2 received; 144 (not sent by 1.0.1) pays a row once. No rows exist (no albumChallenge data); 15 / 56 send none. | handler 144 | - |

## Error answers the client can leave

After an error dialog the client re-sends the same request (same `ruv`) whenever the reply could not be parsed,
and, for an HTTP error, when the action is retryable (`handlers.NON_RETRYABLE` lists the others).

- **Non-retryable refusals** answer HTTP 400 + `ret.error`.
- **Retryable actions** that cannot be answered get `ret.sessionTO` (back to the title):
  - an unknown or expired session;
  - a body that does not decrypt;
  - an exception (logged);
  - a fusion or evolve whose base medal is gone.
- **The last reply per player is kept in `last_replies`**, so the resend is answered from it, even after a restart.
- **Retryable refusals that keep the success shape**, which re-syncs the client:
  - 106 with no open quest (an empty clear);
  - 42 / 52 / 54 refusals;
  - 68 refusals (with the board as owned or unbought).

## Deferred hardening (crafted requests only)

The real 1.0.1 client never sends these, so the server does not refuse them yet. This is the last task, after
everything else, in two parts:
- Anti-cheat, behind an `ANTI_CHEAT` switch, **off by default**: refusing requests that change the sender's own
  account (the table below), so a self-hosted server lets its players cheat.
- Anti-malice, **always on, no switch**: protection against one player harming the server or other players
  (identity, denial of service, input that crashes other players' games, shared raids). Needs its own audit first.

| Area | What a crafted request can do today |
|---|---|
| Battle results | 106 / 113 / 118 add the `getPoint` exp / money / Lux and the `lux` they are sent, with any sign. 106 also adds any `getMaterials` id and number and counts any listed mission. 113 applies any per-part damage. |
| Coliseum | 118 credits the next round without a pending 116. `isSkip` is trusted. |
| Invite codes | Re-sending `inviteCode` in 62 re-arms the bonus paid by 63. 62 also renames the player (no 13-character cap) and changes union after the tutorial. |
| Medal fusion / evolve | 53 accepts unowned, locked or support components and charges for phantom ids. 54 accepts any attachments, including the base, which deletes it, and does not check max level. |
| Balances | 53 / 54 floor Munny at 0 instead of refusing. The tutorial draw never refuses. Union ids (62 / 69) are not range-checked, and 69 does not refuse a change while in a party. |
| Decks / avatars | 43 stores unowned or duplicate medal ids and ignores deck cost. 41 / 62 equip avatar parts the player does not own. |
| Stage / raid starts | 103 starts any stageId and pays the supporter's Friend Points on every call. 111 / 112 accept any party's raidId (a boss no longer active is refused). |
| Purchases | 73 grants from `purchaseData.productId` without a 72 transaction. |
| Items | 48 sells material ids the player does not own (0-count stacks). |
| Input types | Non-numeric ids raise (now answered as an error / return to the title instead of a 500). |
| Concurrency | Requests are serialised on one event loop. Several workers would need locks on the per-user JSON document and unique constraints (chat message numbers, invite codes). |

## Web research, 2026-10-14 (not applied yet)

JP launched 2015-09-03; the English sources start around March-April 2016, so "2015" evidence is JP.

| Guess | Finding | Source (date) | Confidence |
|---|---|---|---|
| F2 | Fusing an identical copy adds its own special-attack dots + 1; caps 1/2/3/5 for 3-6 stars. Matches our rule. | kh13.com synthesis guide (2016-04-28); khux-guides.tumblr.com "efficient ability maxing" (2015-10-05) | high |
| F1 | Fusion Munny per fed medal grows with the base medal's level (about 100 at LV 1, 400 at LV 20). Nothing on a max-level discount. | GameFAQs Q&A 425818 (about 2016, search snippet) | low |
| O8 | Before JP 1.20, a shared medal earned its owner 10 Friend Points per use by a party member, 5 by anyone else (Friend Draw: 100 points). Nothing on points for the user. | khuxwiki Quest_Key / Currencies (undated, about JP) | high |
| S3 | **[user, later: our own server]** The support list remembered your last used supporter and listed them first when they appeared again; maybe sorted by power after that (unsure). A QoL for the custom server later; the 1.0.1 list keeps rule S2. | handler 102 | user |
| O9 | Medal box starts at 50; +5 slots per 100 Jewels. | khux-guides Q&A (2016-03-13); kh13 players' guide p.2 (2016) | medium-high |
| T2 | "Once the download finishes, you will receive 300 jewels"; 300 Jewels = 1 medal. Nothing confirms KH II King Mickey. | kh13 players' guide p.2 (2016) | medium |
| O13 | Launch campaign 2015-09-03..13: raid battles gave 1.5x Lux and half AP; 50 Jewels per login. Suggests luxGetRatio is a campaign multiplier. | 4gamer.net/games/301/G030184/20150903043 (2015-09-03) | medium-high |
| O15 | **[not applied, user 2026-10-14: our daily reset stays 12:00 server time]** Global: the day starts 00:00 PT (07:00 UTC in summer). JP: weekly reset Monday 04:00 JST (unverified). The wiki's 11:00 UTC is 2018+. | khinsider event notices (2016) | medium |
| O7 | **[settled: user]** The daily login bonus is a streak (consecutive days; a missed day restarts it); the other counter is total days. `continueLoginCount` = the streak. | user; Twinfinite guide (2016, snippet) | settled |
| O12 | **[settled: user]** After a crash or closing the app, the game goes back into the quest in progress. Returning to the same room came later (1.0.1 cannot record which area/portal you were in), so in 1.0.1 the quest restarts. | user; GameFAQs "App Crashing" (2016, snippet) | settled |
| O5, O6, O14 | Nothing found. | - | - |
