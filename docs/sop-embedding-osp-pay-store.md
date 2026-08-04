# SOP: Embedding an OSP Pay Store into a CMS Website

**Standard Operating Procedure**

| | |
|-----------------------|-----------------------------------------------|
| **Process owner**     | Pay Support Team |
| **Applies to**        | Support, Onboarding, and Pay Support staff embedding OSP (Online School Payments) stores into an Edlio CMS website |
| **Last reviewed**     | 2026-08-04 |
| **Related references**| Jeff Forslund's OSP embedding KB (Google Docs); Jira ticket OSPON-496 (St. Pius X example) |

---

## 1. Purpose

This SOP describes how to embed an **OSP Pay store** (a store hosted on `osp.osmsinc.com`) into an **Edlio CMS website** so the store renders correctly on the school's public Pages.

It covers the two things that must both be correct for a store to load:

1. The **store embed configuration** placed on the CMS page (specifically the `websiteId`), and
2. The **`web.config` allow-list update** on the OSP/Pay server that authorizes the school's domain to host the embed.

This procedure applies whether the school is on a shared/mega site or, as with schools that have their own store setup (e.g. multiple bank accounts requiring district-style treatment), on their own standalone site. In both cases the embed procedure is the same as embedding individual Pay school pages from a district Pay site.

## 2. Scope

- **In scope:** Requesting, configuring, and verifying an OSP store embed on a CMS website; updating the OSP `web.config` domain allow-list.
- **Out of scope:** Creating the OSP store itself, store category/product setup, and Pay accounting configuration.

---

## 3. ⚠️ Critical: `websiteId` is NOT the IWAS Website ID

The single most common failure is using the wrong `websiteId` in the embed.

- The `websiteId` is defined **from the Pay system's point of view**, not the CMS's.
- It is the **first path segment of the OSP store URL**, immediately after the host.
- **Do NOT** use the Website ID shown in IWAS — that is a CMS-side identifier and will cause the store to fail to load.

**Example (Oglethorpe Charter School):**

```
Store URL:
https://osp.osmsinc.com/oglethorpecharter/BVModules/CategoryTemplates/Detailed%20List%20with%20Properties/Category.aspx?categoryid=90711
                        ^^^^^^^^^^^^^^^^^
                        websiteId = "oglethorpecharter"
```

- ✅ Correct `websiteId`: `oglethorpecharter` (first path segment of the store URL)
- ❌ Incorrect `websiteId`: `OGLCS` (this was the IWAS Website ID — using it caused the store not to load)

Always read the `websiteId` from the store URL you were given, character-for-character.

---

## 4. Roles & Responsibilities

| Role | Responsibility |
|------|----------------|
| **Requester** (Support / Onboarding) | Confirms the store is built, collects the required information (Section 6), submits the request, and verifies the store loads after the change. |
| **Pay Support Team** | Receives the request, updates the OSP `web.config` domain allow-list, verifies/corrects the embed `websiteId`, and confirms completion. |
| **Pay / Engineering** | Handles the standing improvement work (auto-including the school domain during onboarding). Not required for a routine embed. |

---

## 5. Where to submit the request

- Submit embed requests in the **`#pay-support-team-help`** Slack channel.
- A Slack message is sufficient — a separate email to the ask-it inbox is **not** required, and ask-it is **not** the correct intake path for this request.
- If you don't have access to `#pay-support-team-help`, ask a Pay Support Team member to add you.
- Optionally, file a Jira ticket in the **OSPON** project for tracking (see OSPON-496 as a template).

---

## 6. Information to include in the request

Provide all of the following so the Pay Support Team can act without follow-up:

1. **School name** and **IWAS link** (e.g. `admin.svc.int.edlio.net/.../ShowSchoolData&REC_ID=<id>`).
2. **CMS Page URL(s)** where the store is (or will be) embedded — one line per page.
3. **OSP store URL(s)**, one per store, e.g.:
   - School Store
   - Media Center Fines / other categories
4. The **school website domain(s)** that must be allow-listed in `web.config` (e.g. `www.oglethorpecharter.org`).
5. The **`websiteId`** you extracted from the store URL (first path segment), so it can be cross-checked.

---

## 7. Procedure — Pay Support Team

### 7.1 Validate the request
1. Confirm each OSP store URL loads directly in a browser.
2. Extract the **`websiteId`** from the first path segment of each store URL.
3. Identify the school domain(s) to be authorized from the CMS Page URL(s).

### 7.2 Correct the embed `websiteId` (if needed)
1. In the CMS **File Manager**, open the embedded store configuration on each affected Page.
2. Confirm the `websiteId` field matches the store URL's first path segment.
3. If it was set to the IWAS Website ID (or anything else), **correct it** to the store-URL value and save.
   > This is exactly the fix applied for Oglethorpe: `websiteId` was `OGLCS` and had to be changed to `oglethorpecharter`.

### 7.3 Update the OSP `web.config`
1. On the OSP/Pay server, open the store's `web.config`.
2. Add the school's website domain(s) to the domain allow-list that authorizes cross-site embedding.
3. Save and deploy the updated `web.config`.
4. Clear/recycle any relevant cache so the change takes effect.

### 7.4 Confirm
1. Load each CMS Page and confirm the store renders.
2. Reply in `#pay-support-team-help` (and update the Jira ticket, if used) confirming: **`web.config` updated ✅** and the stores are loading.

---

## 8. Procedure — Requester (CMS embed & verification)

1. Embed the OSP store on the target CMS Page(s) using the store embed mechanism, ensuring the **`websiteId`** equals the **first path segment of the OSP store URL** (see Section 3).
2. After the Pay Support Team confirms the `web.config` update, **hard-refresh** each Page and verify:
   - The store renders (categories/products visible), and
   - No cross-origin / "not authorized" error appears.
3. If the store still doesn't load, re-check the `websiteId` first, then confirm the domain was added to `web.config`.

---

## 9. Verification checklist

- [ ] `websiteId` on each Page equals the store URL's first path segment (not the IWAS Website ID).
- [ ] School domain(s) added to the OSP `web.config` allow-list.
- [ ] `web.config` deployed and cache cleared.
- [ ] Each CMS Page loads the store with no errors.
- [ ] Completion confirmed in `#pay-support-team-help` (and OSPON Jira ticket, if used).

---

## 10. Quick-reference: field sources

| Field | Where to get it |
|-------|-----------------|
| `websiteId` | **First path segment of the OSP store URL** (Pay system's identifier) — e.g. `oglethorpecharter` |
| `categoryid` | Query string of the OSP store URL (e.g. `categoryid=90711`) |
| School domain(s) to allow-list | The CMS Page URL host (e.g. `www.oglethorpecharter.org`) |
| IWAS Website ID | ⚠️ CMS-side identifier — **do not** use this as `websiteId` |

---

## 11. Known limitations & standing work

- **A per-embed `web.config` update is currently required for every new store/domain.** Until domain auto-inclusion is built, each new embed must be requested via `#pay-support-team-help`.
- Pay/Engineering is evaluating including the school's domain in the `web.config` **by default during onboarding**, which would remove the per-store request. This is not yet available.
- Until then, continue to raise each embed as a Slack request in `#pay-support-team-help`.
