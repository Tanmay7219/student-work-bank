# Deploy Work Bank

GitHub Pages only serves static files and cannot run this Django application.
The `render.yaml` Blueprint configures a Django web service and a PostgreSQL
database on Render.

## Create the Render deployment

1. Sign in to [Render](https://render.com/).
2. Choose **New** → **Blueprint** and connect this GitHub repository.
3. Review the web service and database resources from `render.yaml`, then
   create the Blueprint.
4. When the first deploy completes, open the service's `onrender.com` URL.

The included free plans are intended for a demo. Render's free database may
expire, and free web services can spin down when idle. Review Render's current
plan limits before using this deployment for real users or persistent data.
