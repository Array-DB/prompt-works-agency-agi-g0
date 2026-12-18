"""Modeled work accounting; not equivalent physical resource accounting."""
def account(details, work, warm):
    def checked(value):
        if type(value) is not int or value<0:
            raise ValueError("invalid work counter")
        return value
    acquisition=sum(checked(details.get(k,0)) for k in ("acquisition_work","family_induction_work","family_calibration_work"))
    calibration=sum(checked(row[k]) for row in details.get("m15_calibration_costs",()) for k in ("transfer_work","arbitration_direct_work","arbitration_compose_work"))
    setup=acquisition+calibration
    return {arm:{"task_work":checked(cost),"setup_work":setup if arm in warm else 0,
                 "net_work":cost+(setup if arm in warm else 0)} for arm,cost in work.items()}
