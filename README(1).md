# MPLADS INTELLIGENCE
Karnataka AI-Powered Development & Project Monitoring System (academic prototype)

## GitHub repository structure
Upload every item in this folder to the ROOT of your GitHub repository:

- `app.py` (Streamlit main file)
- `database.py`
- `auth_backend.py`
- `requirements.txt`
- `schema.sql`
- `mplads_recommended.csv`
- `mplads_sanctioned.csv`
- `mplads_completed.csv`
- `.streamlit/config.toml`

## Streamlit Cloud
1. Push the files and CSV datasets to GitHub.
2. In Streamlit Community Cloud, choose your repository and branch.
3. Set **Main file path** to `app.py`.
4. Deploy.

## Supabase setup
1. Open your Supabase project -> SQL Editor.
2. Paste and run all of `schema.sql`.
3. Open Project Settings -> API. Copy the Project URL and the publishable/anon key.
4. In Streamlit Cloud -> App -> Settings -> Secrets, add:

```toml
SUPABASE_URL = "https://YOUR_PROJECT.supabase.co"
SUPABASE_KEY = "YOUR_PUBLISHABLE_OR_ANON_KEY"
```

Never use the `service_role` key in Streamlit secrets or client-side code.

5. In Supabase -> Authentication -> Users, create staff users.
6. Copy each Auth user UUID. In SQL Editor, add a profile:

```sql
insert into public.profiles (id,email,full_name,role)
values ('AUTH-USER-UUID','admin@example.com','Portal Administrator','admin');
```

Use role `admin` or `officer`. Set `is_active` to false to disable a profile.

## Included functions
- Source CSV lifecycle merge and project explorer
- Executive dashboard and financial summaries
- District/IDA source-label monitoring
- Explainable rule-based AI screening
- Leadership information section
- Nine-image illustrative infrastructure gallery
- Citizen feedback stored in Supabase
- CSV report downloads
- Supabase email/password authentication
- Admin project entry and staff progress updates
- Ivory / forest-green / gold theme

## Important data notes
- The source exports do not provide verified GPS coordinates or consistently structured district boundary identifiers. The district page therefore reports source IDA labels and does not invent map pins or district polygons.
- AI Project Intelligence is explainable rule-based screening, not a trained predictive model or an allegation of wrongdoing.
- Gallery images are illustrative stock photographs, not evidence of actual MPLADS works.
- Leadership names/designations and official portraits must be verified before public release.
- Without Supabase secrets, public dashboard and source CSV modules run; persistent feedback and staff login/edit functions require Supabase.

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```
