# portal

The web front end of the portal at https://dns-web-portal.netlify.app/ (thesis section 4.6). The live site is deployed from https://github.com/nicholaskernan/netlify-site, which also holds the monthly data and the pre-rendered graph images it serves.

| File | What it is |
| --- | --- |
| `index.html` | The page: a map of the probes measured in a chosen month and region (green for successful, black for failed), and a picker for CDN, measure (DNS or mapping latency), mean or median, region and IP version that shows the matching graph. Replace `YOUR_GOOGLE_MAPS_API_KEY` with your own Google Maps JavaScript API key to run it. |
| `functions/months.js` | Netlify function that lists the months available. |
| `functions/probes.js` | Netlify function that returns each probe's location and whether it succeeded in the chosen month and region. |
| `functions/graphs.js` | Netlify function that returns the address of the graph image for the chosen options. |
| `functions/hello.js` | Test function. |
| `netlify.toml` | Netlify build settings. |
| `trim_folders.py` | Copied a month's results into the site's layout, keeping only the files the site reads. |
| `github_script.sh` | Committed and pushed a month's data and images to the site repository, which made Netlify redeploy. |

The functions read `data/` and `images/` folders laid out as in the site repository. Each month a script on the measurement server ran `trim_folders.py` and `github_script.sh`. That script is not in this repository.
