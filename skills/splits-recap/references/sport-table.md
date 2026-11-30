# How each sport is counted

The top 3 sports are picked by **hours moving**. Each sport has one headline number, and its ghost bar compares that number with last year.

| Family | Strava types | Headline | Phrases (ridge / coast / topo) | Best efforts slide |
|---|---|---|---|---|
| Run | Run, TrailRun, VirtualRun | distance | "on foot" / "run" | Mile, 5K, 10K, Half, Marathon: the 3 with a comparison first |
| Bike | Ride, VirtualRide, MountainBikeRide, GravelRide, EBike… | distance | "on two wheels" / "ridden" | 20 min, 5 min, 1 hr, 1 min, 5 s power: the first 3 that exist |
| Swim | Swim | distance | "in the water" / "swum" | none from the connector |
| Walk / Hike | Walk / Hike | distance | "on walks", "on trails" | none |
| Lift | WeightTraining, Crossfit | hours | "under the bar" / "lifted" | none |
| Yoga | Yoga, Pilates | hours | "on the mat" | none |
| Ski | AlpineSki, BackcountrySki, NordicSki, Snowboard | hours | "on snow" / "skied" | none |
| Row | Rowing, VirtualRow | distance | "on the water" / "rowed" | none |
| Golf | Golf | count (rounds) | "of golf" / "played" | none |
| Named by the athlete | Workout (via sport_map.json) | count, in their unit | "of <name>" / "played" | none |

- The best-efforts slide goes right after the first top-3 sport that has efforts. If none of the top 3 is a run or a ride, slide 5 shows year highs instead.
- When last year's number is under 10% of this year's, the bar says "New this year" instead of a +4,000%.
- Times count lower as better. Power counts higher as better. A drop is shown as a drop.
- Highlights are computed from the data, never invented:
  - earliest start (after 3 am);
  - biggest single climb (marked "virtual" for Zwift and similar);
  - swim-bike-run days;
  - coldest start, when the weather data exists;
  - sports with zero sessions last year.
