# Re-runs the result saving, analysis and graph steps for the current month, without new measurements.

from datetime import datetime, timedelta
import calendar

import save_results
import cdn_setup
import get_cdf_data
import make_cdfs
  
date = datetime.now()
month = calendar.month_name[date.month] + "_" + str(date.year)

if date.month == 1:
    prev_month = calendar.month_name[12] + "_" + str(date.year - 1)
else:
    prev_month = calendar.month_name[date.month - 1] + "_" + str(date.year)

save_results.main(month, prev_month)
cdn_setup.main(month)
get_cdf_data.main(month)
make_cdfs.main(month)

