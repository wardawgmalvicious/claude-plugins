# Capacity overage: what it buys, its price, and setting it

It pays the debt off at the point delays would start, so throttling does
not ([overview](https://learn.microsoft.com/fabric/enterprise/capacity-overage-overview),
[enable](https://learn.microsoft.com/fabric/enterprise/enable-capacity-overage)).

Links were read 2026-12-22. The REST calls have not been run.

## 1. Turn it on, or not

**On, with a threshold you would accept as a daily bill, where uptime
matters and overloads are rare or small.** Off, or a bigger SKU instead,
where the capacity is full on most days: past a third of the SKU's daily
CU-hours, overage costs what scaling up does.

- Set per capacity by a capacity admin; F SKUs only, never F0. **On by
  default, at 25% of the SKU's daily CU-hours, for a capacity created
  now**; an older one can have it off (observed 2026-12-22, one F16). So
  read the setting before advising on it: Learn's overview itself calls
  overage "an opt-in feature" and "enabled by default".
- It starts when *Interactive delay %* passes 100 and bills the cumulative
  carryforward at that point. No overage, no charge. Its meter is
  `Capacity Overage Capacity Usage CU`.
- **Turned on during throttling, it bills the debt already built up.**
- **It pays off the current window only, never future debt**, so a deep
  overload can run on to the threshold.
- **The threshold is no hard cap.** It is CU-hours over a rolling 24 hours,
  checked every five minutes; past it, running operations finish and are
  billed, and throttling resumes for the rest.
- Keep the threshold under a third of the SKU's daily CU-hours, 128 on an
  F16, where the cost matches scaling up. It takes quota even unused, 1/24
  of it in CUs.
- It adds no speed, and admits jobs that would have been refused. **To keep
  new background jobs out during background rejection, set surge
  protection's rejection threshold to 100%**
  ([surge-protection.md](surge-protection.md)). At the delay stage that
  setting changes nothing.
- Scaling down with it on can itself cause a charge.
- Lowering the threshold, or turning it off, can start throttling at once.

## 2. Price it

**Price the debt before choosing a bigger SKU**, from the reported figure
([full-capacity.md](full-capacity.md) § 2). One F16 held at 100 to 103% use
for about four hours, its debt peaking at an estimated 3.6 minutes of the
SKU: about 1 CU-hour, some $0.52 at $0.54 a CU-hour (East US 2). That debt
is that section's estimate, so it and its price read low if interactive use
was in the mix, and neither was read from a report of the debt or a bill
(observed 2026-12-22, one F16). The price is the meter's in the Azure retail
prices API, for your region:

```bash
curl -sG https://prices.azure.com/api/retail/prices --data-urlencode "\$filter=serviceName eq 'Microsoft Fabric' and armRegionName eq 'eastus2' and meterName eq 'Capacity Overage Capacity Usage CU'"
```

That price is already three times the pay-as-you-go rate: do not multiply
it again. **The most a day should cost is it times the threshold**, a
little more where running work overshoots.

**Against on-demand billing**: overage bills three times the rate on the
excess alone, on-demand billing one to three times on every CU-hour of its
category. For a category at 1.3 times, overage is the cheaper while under
about 43% of its use is excess (1.3 / 3; derived).

## 3. Set it

By REST, as a capacity admin, user or service principal, with
`Capacity.ReadWrite.All`; a `GET` on the same path reads it
([Update Overage Configuration](https://learn.microsoft.com/rest/api/fabric/core/capacities/update-overage-configuration)):

```http
PATCH https://api.fabric.microsoft.com/v1/capacities/{capacityId}/overageConfiguration

{ "state": "Enabled", "thresholdCapacityUnitHours": 96 }
```

**On a throttled capacity it bills at once, so get the capacity owner's yes
first.** The threshold is a whole number, here 25% of an F16; `0`, or
`"state": "Disabled"`, turns overage off and resets it to 0, so note the
old value. A change can take five minutes.

- **In the portal, go through OneLake catalog, not the Admin portal.** The
  Admin portal refused 19 CU-hours, 5% of an F16, with
  `Enter a whole number of CUhr.`: its box took only steps of 48, from 48
  to 384. OneLake catalog, under *Govern*, *Capacities*, the capacity's
  menu, *Set capacity overage limit*, steps by 1 and took it, read back
  after a reload (observed 2026-12-22, one F16). Learn says both take an
  absolute value.
- **Status differs by page.** Learn's enable page calls overage generally
  available and only its emails preview; its REST page says Preview, and
  both portal pages labelled it *(Preview)*
  (observed 2026-12-22, one tenant).
- *Capacity Notifications* draws every box clear for a few seconds while it
  loads: wait for the recipients to appear before reading or applying it
  (observed 2026-12-22, two loads). Overage emails are chosen there, apart
  from the throttling ones.
