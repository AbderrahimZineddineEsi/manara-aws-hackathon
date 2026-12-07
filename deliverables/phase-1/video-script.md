# Pitch video: starting script

Dar Al-Oud, Always Open · Team SAM (Zineddine, Mazen, Shady, Yaseen) · Phase 1 (deadline 4 Dec 2026, 11:59 PM Saudi time)

This is a first draft to record from. Change the words so they sound like you; keep the timings.

## The rules that matter (from the English brief)

- **5:00 maximum, strictly enforced** (over 5 minutes may be disqualified). This script is timed at about **4:35**, so you have 25 seconds of margin. Check the final file's length before uploading.
- Strong hook in the first 10 seconds. **Faces on camera in the introduction and the closing.**
- Don't read the slides word for word; the slides support what you say.
- No copyrighted music. Background music is optional; keep it quiet.
- Upload to YouTube (unlisted), Google Drive or Dropbox, set "anyone with the link can view", and **open the link in a private/incognito window** to test it before submitting.
- The English table includes a 45-second **local demo**; the Arabic table doesn't. This script follows the English one. If you skip the demo, give its 45 seconds to parts 3 and 4.

## Timing plan

| # | Part (brief) | Time | Length | On screen | Words |
|---|---|---|---|---|---|
| 1 | Introduction | 0:00–0:25 | 25 s | Faces, then slide 1 | 58 |
| 2 | Problem and customer | 0:25–1:05 | 40 s | Slides 2 and 4 | 97 |
| 3 | Solution overview | 1:05–1:55 | 50 s | Slide 3 | 117 |
| 4 | Architecture and migration plan | 1:55–2:50 | 55 s | Slide 6, then slide 5 (resilience + AI adviser) | 125 |
| 5 | Live demo (local) | 2:50–3:35 | 45 s | Browser: the store on localhost | 85 |
| 6 | Business case and Vision 2030 | 3:35–4:05 | 30 s | Slides 7 and 8 | 73 |
| 7 | Impact and closing | 4:05–4:35 | 30 s | Slides 9 and 10, then faces | 71 |

626 words: about 4:20 of speech at a calm 145 words a minute, plus transitions. Spoken numbers are rounded ("about eight thousand riyals"); the slides show the exact figures.

---

## 1. Introduction (0:00–0:25)

**On screen:** the four of you on camera for the first 10 seconds, then slide 1. Text overlay: *Team SAM · Dar Al-Oud, Always Open*.

**Speaker 1 (Zineddine):**
> Last Ramadan, a power cut in Madinah switched off one computer, and with it a family's whole online store. For two days, on the busiest nights of the year. About eighteen thousand riyals of sales, gone.
>
> We're Team SAM: I'm Zineddine, with Mazen, Shady and Yaseen. *(each waves or says their name)* Our project: Dar Al-Oud, Always Open.

## 2. Problem and customer (0:25–1:05)

**On screen:** slide 2; switch to slide 4 at "Meet Abu Khalid".

> Dar Al-Oud sells oud, perfume and dates near the Prophet's Mosque. Pilgrims buy in the shop, then keep ordering from home: fifty-nine of its last sixty orders came from abroad, many after midnight.
>
> But the store, its database and its photos all live on one office PC, backed up to a USB stick when Khalid remembers. A second PC wouldn't fix it: same building, same power line, and someone still switches over by hand at two in the morning.
>
> Meet Abu Khalid, the owner. He wants to sell through Ramadan without worrying, at a cost he understands.

## 3. Solution overview (1:05–1:55)

**On screen:** slide 3. Point at the diagram row while you talk, then the must-have cards.

> We move the store to AWS without changing a single line of its code.
>
> Customers reach one secure HTTPS address on CloudFront, which also keeps the product photos close to them, in Jakarta, Cairo or Istanbul. A load balancer sends each visit to one of two servers, in two separate data centres. The database keeps a live standby in a second data centre, backs itself up every day, and can be restored to any second of the last thirty-five days.
>
> In one sentence: the store keeps selling through power cuts, failures and Ramadan peaks, for about four thousand two hundred riyals a year in AWS fees, and the shop spends at least a third less than today.

## 4. Architecture and migration plan (1:55–2:50)

**On screen:** slide 6 first; switch to slide 5 at "If a server dies".

> Here's the architecture. Elastic Beanstalk runs the servers, with safe updates and one-click rollback, instead of EC2 built by hand, where one wrong startup script breaks every new server.
>
> If a server dies, the load balancer skips it and a new one starts within minutes. If a data centre fails, the standby database takes over by itself, with no confirmed order lost. At ten times normal traffic, two servers are under one percent busy. If the whole Region fails, we rebuild in Frankfurt within four hours.
>
> The move is one rehearsed fifteen-minute window. And our GenAI bonus: every Saturday, an AI sales adviser on Amazon Bedrock reads the week's sales and tells Abu Khalid what to restock, bundle or discount. It only suggests; he decides.

## 5. Live demo, local (2:50–3:35)

**On screen:** screen recording of the store at `http://localhost:8000` (setup below). Do the clicks first, then record the voice over them if that's easier.

| Do this | Say this |
|---|---|
| Home page, scroll the catalogue | "This is the real store from the starter kit, running locally with the same command our AWS servers will use." |
| Open **Ajwa Dates**, Add to cart, Cart, Checkout. Country: Indonesia. Place order. | "A customer in Indonesia picks Ajwa dates, checks out, and gets her order number." |
| Open `/admin/orders` (password from your `.env`) | "Abu Khalid sees the order here. On AWS, he also gets an email for every new order." |
| Zoom into the footer: *Served by …* | "This line shows which server answered. In Phase 2 a judge will stop one of our two servers, and this line will simply switch to the other one while the store keeps taking orders." |

Tips: fill the checkout form with browser autofill so it takes seconds; you may speed the clicking up to 1.5× in editing. Optional extra (5 s, only if time allows): the showcase page `showcase/index.html` stopping a server, and say clearly that it is **our simulation**, not AWS.

**GenAI in the demo (optional, only if real):** paste `genai/adviser-system-prompt.md` and `genai/sample-input-2026-10-17.json` into Claude and show the advice it writes from the starter data, saying exactly that ("the adviser's prompt, run on the starter data"). Don't show text you wrote yourselves as AI output; without a real run, slide 5's example is enough (it says it's an example).

## 6. Business case and Vision 2030 (3:35–4:05)

**On screen:** slide 7; switch to slide 8 at "For Vision 2030".

> Today the PC, its electricity and Khalid's time cost about eight thousand riyals a year. On AWS: about four thousand two hundred in fees, plus an hour or two of his time a month. That's thirty-three to forty percent less, and a power cut no longer costs three hundred and seventy-five riyals an hour.
>
> For Vision 2030: a small family business goes digital, pilgrims stay connected to Madinah, and the skills stay local.

## 7. Impact and closing (4:05–4:35)

**On screen:** slide 9, then slide 10, then the three of you on camera for the last line. Overlay with your contact link.

> Our targets: ninety-nine point nine percent uptime, minutes to recover from a failed server, no confirmed order lost, and Khalid's time down from ten hours a month to one or two. And the same template can serve any small shop in Madinah.
>
> In Phase 2 we build the network and the database first, and we rehearse the failure test. Thank you to the judges, the mentors and Manara. We're Team SAM.

---

## If you run long, cut these first

1. Part 3: "in Jakarta, Cairo or Istanbul" (−3 s).
2. Part 4: the sentence about building EC2 by hand (−7 s). Keep it if you can: "why not X" is what judges listen for.
3. Part 6: the last sentence of the business case (−5 s).
4. Part 5: the admin-page step (−8 s).

## Running the store locally for the demo

From `dar-al-oud-store/`:

```bash
# 1. A database with the store data loaded (option A, from the README)
docker compose up -d

# Option B if the MySQL image pull is too slow: MariaDB loads store.sql as it is
docker run -d --name store-db -p 3306:3306 \
  -e MARIADB_ROOT_PASSWORD=root-dev-only -e MARIADB_DATABASE=store \
  -e MARIADB_USER=store -e MARIADB_PASSWORD=change-me \
  -v "$PWD/store.sql:/docker-entrypoint-initdb.d/store.sql:ro" mariadb:11

# 2. Packages (the .venv already exists; fish: source .venv/bin/activate.fish)
source .venv/bin/activate
pip install -r requirements.txt

# 3. Settings: copy, then set ADMIN_PASSWORD (e.g. demo) and a long SECRET_KEY
cp .env.example .env

# 4. Start it with the production server, as on AWS (works in bash, zsh and fish)
env $(grep -v '^#' .env | xargs) gunicorn -w 5 -b 0.0.0.0:8000 app:app     # bash/zsh
env (grep -v '^#' .env | grep .) gunicorn -w 5 -b 0.0.0.0:8000 app:app      # fish
```

Open `http://localhost:8000`. On the first start the database container loads `store.sql`, so wait up to a minute before opening the first page.

## Recording checklist

- Quiet room, light in front of you, laptop mic is fine. Record a 10-second test and listen to it.
- Screen recording: OBS Studio (or your system recorder) at 1920×1080; present the slides full screen.
- Keep edits simple: cuts and plain fades. Add text overlays for the team name, the project name and the contact line.
- Export MP4 (H.264), 1080p. Check the length is under 5:00.
- Upload unlisted, test the link in an incognito window, then submit on the portal: team name, members, project name, video link, slide deck (PDF).
