# Activating an application

What a person does once, in a browser, so a backend can refresh from
then on: the two activation flows, the code exchange, re-activating
after a scope change, and keeping the client secret alive. Every quoted
line is Paycor's, from its Guides (read 2026-12-04), under the section
named. Nobody behind this skill ran an activation: where a repo has its
own runbook, follow that, and use this to check it.

## What must exist first

"Your application will not be able to access any data until a Legal
Entity/Client has Activated – that is, chosen to give your application
access to their data" (§ Application Activation). An activation needs:

- the application's **OAuth Client ID** and **OAuth Client Secret**,
  the secret shown once at creation: it "will not be able to be
  retrieved once this screen is closed";
- its **APIm Subscription Key**, on the Security Connections tab;
- its current **Scope Name**, on the General tab, which changes with
  every save of the Data Access tab;
- **a person with the Company, HR or Payroll admin role** in Paycor:
  that role "is required to complete the activation process in the
  production environment", where "a developer will not have access to
  activate applications".

## Simple Client Activation

The route for a company activating its own application.

| Environment | URL |
| --- | --- |
| Production | `/AppActivation/ClientActivation` on the Paycor web app's sign-in host |
| Sandbox | the same path on that host's `-demo` twin |

Paycor's [Guides](https://developers.paycor.com/guides) give both URLs in
full, under this section's name.

1. The admin opens the URL and signs in. A 403 there means the person
   "does not have the proper HR/Payroll/Company Paycor Perform role".
2. They enter the OAuth Client ID and the Scope Name, leave the default
   Redirect URL as it is, and choose Initiate.
3. They review the access the scope asks for, then pick "one or more
   Paycor Client IDs (Legal Entity IDs) to integrate, provided they all
   belong to the same company", agree to the terms and choose Integrate.
4. They enter the OAuth Client ID and the OAuth Client Secret and
   submit, **within 10 minutes**: "A code can only be used once. To
   retry, you will need to go back to Step 1".
5. The page shows the access token and the refresh token to copy.

**The refresh token passes through that person's screen.** Have it put
straight into the secret store, under its legal entity, and never into
a chat, an email, a ticket or a file in the repo.

## Authorization Code flow

For an application that receives the code at its own redirect URL.

| Environment | Base URL |
| --- | --- |
| Production | `/AppActivation/Authorize` on the Paycor web app's sign-in host |
| Sandbox | the same path on that host's `-demo` twin |

The Guides give both in full, under this section's name.

```text
?client_id=<OAuth Client ID>
&scope=<Scope Name>+offline_access
&response_type=code
&redirect_uri=<a redirect URL registered for the application>
&subscription-key=<APIm Subscription Key>
&code_challenge=<PKCE code challenge>
&code_challenge_method=s256
```

- **`offline_access` is what yields a refresh token.** "If you leave off
  offline_access, then you will not receive a refresh_token".
- **Join the scope and `offline_access` with `+` or a space, never
  `%2b`**: "The authorization will show an error if you use %2b".
- **Register the redirect URL first**, on the Security Connections tab,
  as an "Approved Return OAuth URL". It "cannot use any querystring
  parameters".
- **The PKCE pair is the caller's to generate**, and "The code_verifier
  must correspond to the code_challenge used. They cannot be equal."
- **To activate legal entities of a second company**, "the client user
  will need to repeat the activation flow".

The redirect carries `code`, `state` and `scope`: the code for the
exchange below, a state Paycor describes as "Base64 encoded Client(s)
and tenantID", and the scope this activation activated.

**Exchange the code within 10 minutes, once**:

```text
POST {API host}/sts/v1/common/token?subscription-key=<APIm Subscription Key>
Form-URL encoded body ("cannot use JSON or querystring"):
code=<code from the redirect>
client_id=<OAuth Client ID>
client_secret=<OAuth Client Secret>
grant_type=authorization_code
redirect_uri=<the redirect URL>
code_verifier=<PKCE code verifier>
```

The answer holds `access_token`, `expires_in`, `token_type` and
`refresh_token`. Store the refresh token at once, "associated with the
Legal Entity that was activated (as sent back in the State)".

**When the authorize page says "There was a problem with the
request."**, its message names the parameter (§ FAQ): `OAuthClientId`,
`Scope`, `ResponseType`, `CodeChallenge`, `CodeChallengeMethod` or
`RedirectUrl` "is required", the scope "should contain
'offline_access'", or the redirect URL "has not been configured" or "is
not available in the list of Redirect Urls configured".

## After a Data Access change

A save on the Data Access tab makes a new version and Scope Name, and
the legal entity is still activated on the old one until an admin runs
an activation again with the new name (`SKILL.md` §3). To see which
scope a legal entity holds, the application's General tab has **View
Activated legal Entities**, listing each "Legal Entity ID, Activation
Date, Scope Name, Scope Version Number, Scope Creation Date"
(§ Managing Applications). Compare its Scope Name with the application's
current one before blaming the token.

## Keeping the client secret alive

- **It expires every 365 days**, and after that no token can be
  refreshed (`SKILL.md` §1).
- **Regenerate it on the Security Connections tab** before then. "Upon
  generating a new Client Secret, the previous client secret will be
  immediately set to expire in 30 days, or the original expiration
  date, whichever date is sooner": so the old one covers the switch,
  and the new one must reach the secret store within that time.
- **A View Only user cannot regenerate it.**
- **On a breach**, the 30 days are too long: Paycor says to "notify
  your Paycor contact immediately".

## Two settings that stop every call

- **Allowed IP address**, an optional field of the application: "If
  specified it allows retreieval of access and refresh tokens from
  these IP addresses only", IPv4 or IPv6
  (the portal's own text, read 2026-12-04).
  A refresh from any other address then fails; how it fails was not
  seen. Check it when a job moves to a new host.
- **Deleting the application**: "If any existing legal entities are
  activated and calling Public APIs with the application that is being
  deleted, the API calls will immediately start to fail."

## The sandbox

A separate environment with its own portal,
`https://developers-sandbox.paycor.com/`, API host and activation URLs,
and "separate sign-in credentials" (§ Environments Overview). An
account is requested through the portal's Support form, and "The
expected turnaround time for a Sandbox environment creation is 5
business days". There "the provided credentials will have the proper
role to authorize access", so a developer can activate alone. Nobody
behind this skill has used it.
