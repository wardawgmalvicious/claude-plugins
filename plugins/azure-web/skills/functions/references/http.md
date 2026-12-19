# HTTP on Flex Consumption: the deadline, concurrency, streams, routes

Read from `SKILL.md` §§ 2 to 5. What an HTTP-triggered function on a
Flex Consumption plan is held to that its own settings do not show: a
deadline the load balancer keeps, a concurrency the instance size sets,
a body that is buffered unless streams are on, and two root paths the
host keeps for itself.

Pages behind the cited lines, read 2026-12-15:
[functions-scale](https://learn.microsoft.com/azure/azure-functions/functions-scale),
[functions-bindings-http-webhook-trigger](https://learn.microsoft.com/azure/azure-functions/functions-bindings-http-webhook-trigger),
[functions-concurrency](https://learn.microsoft.com/azure/azure-functions/functions-concurrency),
[flex-consumption-plan](https://learn.microsoft.com/azure/azure-functions/flex-consumption-plan),
[flex-consumption-how-to](https://learn.microsoft.com/azure/azure-functions/flex-consumption-how-to),
[node-http-stream](https://learn.microsoft.com/azure/azure-functions/node-http-stream),
[functions-reference-node](https://learn.microsoft.com/azure/azure-functions/functions-reference-node?pivots=nodejs-model-v4),
[functions-node-troubleshoot](https://learn.microsoft.com/azure/azure-functions/functions-node-troubleshoot?pivots=nodejs-model-v4),
[functions-app-settings](https://learn.microsoft.com/azure/azure-functions/functions-app-settings)
and the
[Microsoft.Web/sites template reference](https://learn.microsoft.com/azure/templates/microsoft.web/sites).

## An answer has 230 seconds, whatever `functionTimeout` says

**Two clocks run, and only one is the app's.** `functionTimeout` in
`host.json` bounds an execution: on Flex Consumption it defaults to 30
minutes and its maximum is unbounded, "There's no maximum execution
timeout duration enforced. However, the grace period given to a
function execution is 60 minutes during scale in for the Flex
Consumption and Premium plans, and a grace period of 10 minutes is
given during platform updates."

The HTTP answer has its own: "Regardless of the function app timeout
setting, 230 seconds is the maximum amount of time that an HTTP
triggered function can take to respond to a request. This limit exists
because of the default idle timeout of Azure Load Balancer."

**Past it the caller gets a 502 the function never sent, and the
function runs on**: "If a function that uses the HTTP trigger doesn't
complete within 230 seconds, the Azure Load Balancer will time out and
return an HTTP 502 error. The function will continue running but will
be unable to return an HTTP response." So the app's logs show an
invocation that ended well, later, while the caller saw a failure, and
a caller's retry can arrive while the first run is still going.

- **Answer before the load balancer does.** One client's proxy ends a
  request itself at 220 seconds with a 504 and logs the elapsed time,
  so the failure has the app's own status and a log line beside it (observed 2026-12-15, one client's Flex Consumption app, Node 22).
- **Or take the work out of the request**, Learn's answer: "consider
  using the Durable Functions async pattern or defer the actual work
  and return an immediate response", and on the trigger's page, "follow
  async patterns and return a location where you can ping the status
  of the request".
- **A stream is not shown to escape it.** No page read says whether a
  response still streaming at 230 seconds is cut: hold the whole answer
  to the deadline until a run shows otherwise.

`app-service` is the home of the web request's timeout, which its page
gives as 230 seconds on Windows and 240 on Linux. The Functions pages
give 230 and name no operating system, and Flex Consumption runs on
Linux alone: design to 230.

## Concurrency follows instance memory

"*Applies only to the Flex Consumption plan*": an instance takes a
fixed number of HTTP requests at once, and the default comes from its
memory size.

| Instance size (MB) | Default concurrency | CPU cores |
| --- | --- | --- |
| 512 | 4 | 0.25 |
| 2,048 | 16 | 1 |
| 4,096 | 32 | 2 |

"In Python apps, all instance sizes use an HTTP trigger concurrency
level of one by default." All HTTP functions in the app share those
instances: "The Flex Consumption plan scales all HTTP trigger functions
together as a group."

**A value set by hand sticks**: "When you don't explicitly set an HTTP
concurrency setting, the default concurrency increases as shown in the
table when you change the instance size. After you specifically set an
HTTP concurrency value, that value is maintained despite changes in the
instance size." So a later change of memory no longer moves it.

```bash
az functionapp scale config show --resource-group <resource-group> --name <app>
az functionapp scale config set --resource-group <resource-group> --name <app> --trigger-type http --trigger-settings perInstanceConcurrency=<n>
```

The second is Learn's command and a write to the app; neither was run
against an app in this drill, their flags read from `-h` (observed 2026-12-15, azure-cli 2.90.0).
In a template the value is
`functionAppConfig.scaleAndConcurrency.triggers.http.perInstanceConcurrency`,
beside `instanceMemoryMB` and `maximumInstanceCount` (template
reference, API `2025-03-01`). The app setting
`FUNCTIONS_MAX_HTTP_CONCURRENCY` is deprecated on Flex, "Replaced by
scale and concurrency's trigger section", and the `host.json`
`maxConcurrentRequests` row gives defaults for the Consumption, Premium
and Dedicated plans without naming Flex.

**Size a buffered body against memory over concurrency.** "Your
function code and the Functions host share instance resources", and
the defaults keep the same share at every size: 512 over 4, 2,048 over
16 and 4,096 over 32 are each 128 MB per request in flight, before the
host's part. A function that reads a whole body into memory spends
that share once per concurrent request. One client caps a response it
must read whole at 8 MB on 512 MB instances (observed 2026-12-15, one client's Flex Consumption app, Node 22).
Raising concurrency by hand shrinks the share; raising memory with
concurrency left at its default does not grow it.

Fewer, fuller instances or more, emptier ones is the trade Learn
names: "increasing the HTTP concurrency value reduces the number of
instances required to handle HTTP requests. Likewise, decreasing the
HTTP concurrency value requires more instances to handle the same
load."

## Streams on the Node.js v4 model

**A body is buffered whole unless the app turns streams on**, once, in
a file the `main` field loads:

```javascript
const { app } = require("@azure/functions");

app.setup({ enableHttpStream: true });
```

- **It needs** "The `@azure/functions` npm package version 4.3.0 or
  later" and "Azure Functions runtime version 4.28 or later", and the
  v4 model: "HTTP streams aren't supported in the v3 model."
- **`request.text()` buffers anyway**: "Use `request.body` directly to
  get the most benefit from streaming. Methods like `request.text()`
  buffer the entire body and return a string, which defeats the
  purpose of streaming." The body methods run once: "Subsequent calls
  resolve with empty strings or ArrayBuffers."
- **A response streams when its `body` is a stream**, as Learn's
  sample returns `{ body }` for a `createReadStream`.
- **The pages disagree on the body size limit.** node-http-stream:
  "The default maximum body size allowed is `104857600`, which limits
  your requests to a size of about 100 MB." functions-app-settings, on
  the same `FUNCTIONS_REQUEST_BODY_SIZE_LIMIT`: "By default, this
  setting is the maximum request size of 220,200,960 bytes across all
  plans. While you can reduce the body size, you can't increase it
  beyond the default maximum limit." Neither was measured here: treat
  about 100 MB as the safe reading, and past either, Learn's answer is
  a blob and its URL.

**When streaming does not work**, Learn's list: the package version,
the runtime version, that `app.setup({ enableHttpStream: true })` is
called, and the body size setting.

## Routes at the root

"By default, all function routes are prefixed with `api`." An empty
prefix in `host.json` serves them from the app's root, which a
`/.well-known/` endpoint needs:

```json
{
  "extensions": {
    "http": {
      "routePrefix": ""
    }
  }
}
```

**`/admin` and `/runtime` then belong to the host**: "The `/admin` and
`/runtime` paths at the root of your function app are reserved for the
Functions host's own administrative and runtime APIs. The host handles
requests to these paths, and they never reach your functions;
unmatched requests to them return HTTP 404." With the prefix gone,
"avoid function routes that begin with `admin` or `runtime`", and the
same for a function with no `route`: "the function name becomes its
route, so a function named `admin` or `runtime` isn't reachable."

So the symptom is a 404 with no invocation in the app's logs, on a
route whose function is deployed and listed. Rename the route.

On the v4 model a function with no level set is open: "Authorization
defaults to the `anonymous` level."
