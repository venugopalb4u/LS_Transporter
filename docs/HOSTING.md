# Hosting with HTTPS

As LS Stocks: the website on **Azure Static Web Apps**, the API on **Azure Container Apps**, the database on **Neon**, published by GitHub Actions. Azure provides the HTTPS certificates.

## Once

1. **Neon:** create a project (region Singapore is near India) and copy its connection string. A project of its own, or a database in one you already have, both work; LS Port keeps its tables in the schema `lsport`.
2. **GitHub:** the repository is https://github.com/venugopalb4u/LS_Transporter, already set as `origin` of the LS_PORT folder, with the code on `main`.

`backend/.env` is not committed. The workflows are skipped until the setup script has run.

3. **Azure:** in PowerShell, in the LS_PORT folder:

```
az login
gh auth login
.\deploy\setup-azure.ps1
```

It asks for the Neon string and your admin mobile and password for the hosted site, creates the resources, saves the GitHub secrets, publishes, and pauses once while you make the image package public. It can be run again.

4. **Domain (optional):** the script prints the `CNAME` record for `port.venustechnosoft.com` and the command to run after adding it. The site works at its `azurestaticapps.net` address meanwhile.

## Every release after that

Push to `main`. A change under `backend/` releases the API (database migrations run as it starts); a change under `frontend/` publishes the website.

The hosted database starts empty apart from the vehicle types and Indresham. Data on your PC is not copied.

## Looking after it

| Need | Do |
|---|---|
| Forgot the admin password | `.\deploy\setup-azure.ps1 -AdminOnly` |
| API log | `az containerapp logs show -n ls-port-api -g ls-port-rg --follow` |
| Keep the API awake | `az containerapp update -n ls-port-api -g ls-port-rg --min-replicas 1` (costs money) |
| Turn on WhatsApp later | Put the two values in `backend/.env` and run the setup script again |

## Cost and limits

- Built for the free tiers, but check current Azure and Neon limits and set a budget alert in Azure.
- With no visitors the API and database sleep, so the first visit after a quiet time takes several seconds.
- Keep one API instance: the limits on repeated sign-in tries are held in its memory.

## Before villagers use it

- **Registration is open to anyone and mobile numbers are not verified.** Add SMS verification, or watch new accounts in Office > Contacts.
- **Privacy policy** (`/privacy`) and account deletion are built. Put your address, email and phone in `frontend/src/business.ts`, have the text checked by a lawyer (DPDP Act), and give Play Store the `/privacy` and `/delete-account` addresses.
- **Map services:** move off the free public OpenStreetMap servers (`ROUTING_URL`, `GEOCODER_URL`).
- **Backups:** check how far back your Neon plan can restore, and export the data regularly.
