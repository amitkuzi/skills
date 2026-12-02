# Evidence behind the rubric

As of 2026-12-02. Re-verify after 2027-06-01, or as soon as LinkedIn announces a feed change. When a number here changes, update the constant of the same name in `scripts/check_post.py` in the same commit.

Two kinds of claims are mixed below; keep them apart in a review:

- **LinkedIn said it** — rules LinkedIn published. Safe to state as policy.
- **A study found it** — third-party data. Correlation only, often from vendors of LinkedIn tools. Say "data suggests", never "LinkedIn rewards".

## What LinkedIn said

| Claim | Source |
| --- | --- |
| Feed works in two steps. LLM-embedding retrieval matches a post's meaning to a member's interests. A sequential ranker then reads the member's history, including long dwells, likes, comments and shares. The post's text, format and author profile (headline, company, industry) are inputs. | [LinkedIn Engineering, Mar 2026](https://www.linkedin.com/blog/engineering/feed/engineering-the-next-generation-of-linkedins-feed) |
| Shows less engagement bait ("Comment 'Yes' if you agree"), video unrelated to the text, recycled low-substance posts, and comments from pods, automation or unauthorized third-party tools. | [Pressroom, 2026-03-12](https://news.linkedin.com/2026/ImprovingTheFeed) |
| Generic low-effort AI content is less likely to spread beyond the author's network. Using AI to help write is fine if the post carries the author's own voice and perspective. | [Pressroom, Jun 2026](https://news.linkedin.com/2026/keeping-conversations-real-on-linkedin) |

LinkedIn has not published signal weights. Any "a comment is worth N likes" figure is not from LinkedIn ([Growigami's review of LinkedIn's posts, checked 2026-11-11](https://growigami.com/blog/linkedin-algorithm)).

## What studies found

| Topic | Finding | Source and sample | Caveat |
| --- | --- | --- | --- |
| "See more" fold | About 140 characters on mobile and 210 on desktop; line breaks also count. A blank line uses a visible line. | [AuthoredUp](https://authoredup.com/blog/linkedin-character-limit) and preview tools | Approximate; it varies by app version and by whether the post has media. |
| Hook style | Median engagement: story 2.60%, contrarian 2.31%, statement 2.27%, results 2.19%, question 2.16%. | [AuthoredUp](https://authoredup.com/blog/linkedin-hook-examples), 309,614 personal posts, Dec 2025 to May 2026 | Small gaps. The study did not separate "specific" from "generic" questions. |
| Hook length | Median engagement 2.61% for a first line of 0 to 40 characters, and 2.08% for 200 or more. | same | Medians of length groups; read as a direction, not a rule. |
| Closing question | 2.33% with a closing question and 2.26% without, about a 3% relative lift. | same | Nearly no effect. Specificity matters more than presence. |
| Post length | Under 400 characters had a 2.10% median, against 2.61% to 2.67% for 1,301 to 2,500 characters. | AuthoredUp, 372,126 posts, Sep 2025 to Feb 2026, via [Neal Schaffer](https://nealschaffer.com/linkedin-post/) | Correlation. A carousel caption can be short. |
| Format | Document carousels led at a 7.0% average (business pages). | [Socialinsider](https://www.socialinsider.io/social-media-benchmarks/linkedin) | An average, not a median, so not comparable with Taplio. |
| Format | Image 2.77%, document 2.52%, video 2.13% and text 1.98% median engagement. | [Taplio, Mar 2026](https://taplio.com/linkedin-benchmarks/mar-26), 219,456 posts | Medians. Compare only within one source. |
| Links, reported statement | A LinkedIn product director said in a 2025 video Q&A that LinkedIn does not intentionally limit posts with links. | Second-hand, via [ContentIn](https://contentin.io/blog/should-you-put-links-in-linkedin-posts/) | Not a published rule. Measured reach still differs (next row). |
| External links | Reach drops 19% to 36% across studies. The drop is concentrated on company pages; personal profiles are penalty-light but not penalty-free, and the gap grows with follower count. A link moved to the first comment loses many clicks. | [Ordinal, Aug 2026](https://www.tryordinal.com/blog/linkedin-link-penalty-study) | Studies disagree. [MagicPost](https://magicpost.in/blog/linkedin-external-links-reach) finds the cost is mostly the preview card. |
| Author replies | Posts where the author commented in the first hour: 1.10% vs 0.98% engagement. Only 0.63% of posts do this. | [Ordinal](https://www.tryordinal.com/blog/social-media-engagement) | Correlation with a self-selected group. |
| Cadence | 2 to 4 posts a week (van der Blom 2026, 1.3M posts); Buffer found gains at 2 to 5. | [Growigami summary](https://growigami.com/blog/linkedin-algorithm) | Van der Blom's figure is from an interview; the report is gated. |
| Post lifespan | Posts that passed 1,000 impressions took a median of 21 hours to reach half of their reach. | [ContentIn](https://contentin.io/blog/how-long-does-a-linkedin-post-last/) | Small sample: 76 posts from 43 accounts. |
| Timing | Weekdays from 15:00 to 20:00 local time are best, with Wednesday 16:00 top. Sprout Social puts the peak on Tuesday from 11:00 to 17:00. | [Buffer](https://buffer.com/resources/best-time-to-post-on-linkedin/), 4.8M posts; [Sprout](https://sproutsocial.com/best-times-to-post/linkedin-media) | Studies disagree. In Israel the work week is Sunday to Thursday. |
| Hashtags | No meaningful reach effect in either direction. | [LigoSocial](https://ligosocial.com/research/do-hashtags-work-on-linkedin) | Keywords in the text matter more to semantic retrieval. |
| Unicode "bold" | Mathematical Unicode letters are read one character at a time by screen readers and are not matched by search. They exist only for Latin, Greek and digits, so there is no Hebrew "bold". | [Per Axbom](https://axbom.com/dont-fake-bold-and-italic-text-with-unicode) | Some newer readers cope; avoid it for keywords. |

## Script constants

`scripts/check_post.py` uses the constants below. Change a value here and in the script in the same commit.

| Constant | Value | Basis |
| --- | --- | --- |
| `MOBILE_FOLD_CHARS` / `DESKTOP_FOLD_CHARS` | 140 / 210 | "See more" fold row above |
| `MOBILE_FOLD_LINES` | 3 | Preview tools report 2 to 3 visible lines on mobile; 3 is the lenient end |
| `HOOK_IDEAL_CHARS` | 40 | Hook-length row: the edge of the best-performing group, not an optimum |
| `LENGTH_BAND` / `SHORT_POST_CHARS` | 1300–2500 / 400 | Post-length row |
| `POST_LIMIT_CHARS` | 3000 | LinkedIn's post limit. The script checks the larger of the code-point count and the UTF-16 count, because LinkedIn's counting method is not documented. |
| `MAX_HASHTAGS` | 3 | Recommendation; no reach effect in the data |
| `MAX_EMOJI` | 3 | Recommendation (readability, screen readers) |
| `LONG_PARAGRAPH_*` | more than 300 characters, or more than 2 sentences and over 200 characters | The rubric's "one or two sentences per paragraph" (recommendation) |
| `RTL_SHARE` | 1/3 of letters | Heuristic for a right-to-left post that contains many English terms. Use `--lang rtl` to force it. |

## Practical rules that are advice, not data

Label these "recommendation" in a review:

- **Mixed-direction lines.** In Hebrew or Arabic posts, a line whose first letter is Latin usually aligns left. Numbers and bullets before the first word don't change this.
- **Blank lines.** Put no blank line between line 1 and line 2.
- **Code.** Show a short snippet as an image; link long code from a Gist or repository.
- **Privacy.** Remove customer, vendor and internal business details before posting.
- **Incident posts.** Check the employer's policy before writing about an incident.
