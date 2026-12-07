# Scaling explained: CPU credits, thresholds, flapping (for §14)

Written 2026-12-03 to re-explain §14 before the slides. Numbers: t4g.micro in us-east-1 from §26 unless stated.
Sources checked: AWS T4 instance page, EC2 "burstable credits baseline concepts" page, EC2 On-Demand pricing page (Unlimited mode section).

---

## 1. What "baseline" means

A t4g.micro has **2 vCPUs** but is only guaranteed a slice of them.

- It earns **12 CPU credits per hour**. One credit = one vCPU at 100% for one minute.
- 12 credits per hour = 12 vCPU-minutes every 60 minutes = **0.2 vCPU running all the time**.
- 0.2 of 2 vCPUs = **10% average CPU**. That is the **baseline**.
- Unused credits are saved, up to **288** (one day's worth).

| | vCPU | Memory | Baseline (avg CPU) | Credits/hour | Max saved |
|---|---|---|---|---|---|
| t4g.nano | 2 | 0.5 GiB | 5% | 6 | 144 |
| t4g.micro | 2 | 1 GiB | 10% | 12 | 288 |

## 2. What "bursting" means, and when it costs money

- **Bursting** = using more than the baseline. A t4g.micro can use both vCPUs at 100% whenever it needs to.
- Short bursts are paid with **saved credits**: free.
- Our servers run in **Unlimited mode** (the default for T4g). If the server uses more than it earned, it keeps running at full speed. AWS charges the extra only if the **24-hour average** is above the baseline.
- Price of the extra: **$0.04 per vCPU-hour** (T4g, Linux, same in every Region).

**What this means for Ramadan evenings:** a few busy hours followed by a quiet night average out below 10% for the day. The burst is paid from saved credits and costs **$0**.

## 3. ⚠ Correction: §14's cost argument is wrong

§14 says: "Above the baseline we pay $0.04/vCPU-hour, more than a whole extra server (~$0.01/h), so adding a server is cheaper." That compares one **full vCPU** of burst with one **server**, but an extra server only brings **0.2 vCPU** of free CPU.

Comparing the same amount of CPU:

| Way to get 1 extra vCPU for 1 hour | Cost |
|---|---|
| **Burst** on the existing servers | **$0.040** |
| **Add servers:** 5 × t4g.micro (each gives 0.2 vCPU free) = 5 × ($0.0084 server + $0.0009 disk + $0.005 public IPv4) | **$0.071** |

**Bursting is about 44% cheaper per unit of CPU** than adding servers. It is still cheaper ($0.047) even without the public IPv4 charge.

**Consequence:** the 10% threshold can't be justified by cost. It has to come from **speed and safety**, below.

## 4. What the scale-up threshold should be based on

Two business reasons:

1. **Customers wait when the CPU is nearly full.** Pages slow down as average CPU approaches 100%, because requests queue behind each other.
2. **One server can die at any moment** (the must-have, and the live failure test). The survivor then takes the other's load, so **its CPU doubles**. A server at 45% jumps to 90% and slows down. A server at 35% jumps to 70% and copes.

So with 2 servers, the scale-up threshold should keep each server **below about half** of "too busy". Scaling up at **~40% average CPU** is a common starting point (*not an AWS figure*). The load test replaces it with a measured number: the CPU level where pages start to slow.

## 5. Flapping, and how to pick the scale-down threshold

**Flapping** = the group adds a server, then removes it, then adds it again, in a loop.

It happens when removing one server pushes the others straight back above the scale-up line. When one of **n** servers is removed, the same work is shared by n−1, so average CPU becomes:

> new CPU = old CPU × n / (n − 1)

The worst case is going from 3 servers to 2: **× 1.5**.

**Rule:** scale-down threshold × 1.5 must stay clearly below the scale-up threshold.

| Scale up at | Scale-down must be below | Suggested | After removing a server (3→2) |
|---|---|---|---|
| 10% (current §14) | 6.7% | 4% | 6% < 10% ✔ |
| 40% (proposed) | 26.7% | 20% | 30% < 40% ✔ |

## 6. The timers

- **Monitoring period: 5 minutes.** Free basic monitoring sends CPU every 5 minutes. 1-minute metrics cost extra per server.
- **Breach duration: 5 minutes.** The average must stay above the line for one full period. A single spike doesn't add a server.
- **Cooldown: 360 s** (Beanstalk default). After adding a server, wait 6 minutes before deciding again, so the new server has time to start and take load before the group adds another.
- **Total reaction time:** about 5 min to detect + a few minutes to start ≈ **10 minutes**. Fine because Ramadan traffic builds over an evening (§15).

## 7. What happens at 10× normal traffic (option A)

- 10× normal = the Ramadan peak, about **1.7 requests/s** for the whole store (§8).
- Each request ≈ 6 ms of CPU (§10 assumption) → **~0.5% average CPU per server**.
- The 10% rule fires at about 66 requests/s for the store; a 40% rule at about 266 requests/s.
- **Neither fires at 10×.** That is the intended design: the 2 always-on servers already carry 10× with a large margin. Automatic scaling covers what our estimate can't foresee (traffic far above the estimate, an expensive page, a bug). The load test pushes past the threshold to show it firing.

What we say: *"Two servers always run, and they carry the Ramadan peak with room to spare. If traffic goes far beyond what we expect, the store adds servers by itself within about 10 minutes, and removes them when it calms down."*

## 8. t4g.nano in the same terms

- **CPU is not the limit.** At ~0.5% average CPU at the peak, a 5% baseline is still 10× more than needed. Bursting above it would be cheap anyway (section 3).
- **Memory is the only real question.** 0.5 GiB must hold the operating system, nginx, Beanstalk's helper programs and the store. Measured store: ~38 MB per worker + master. **Not measured:** what the operating system and Beanstalk's helpers use (§10 open item, `free -m` on a real server).
- **Saving:** 2 × t4g.micro instance cost $12.26/month → about **$6.13/month (≈ SAR 276/year)**, if nano is half the micro price (*to confirm in the calculator*). Disks and public IPv4 don't change.
