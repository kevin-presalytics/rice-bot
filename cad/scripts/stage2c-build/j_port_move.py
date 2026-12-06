# Stage 2c: charge-port space clashed with D36V50F5_B -> switch at Y -84, charge port at Y -66.
exec(open("/home/kevin/projects/rice-bot/cad/scripts/stage2c-build/lib2c.py").read())
SH.set(SH.getCellFromAlias("pwr_sw_y"), "-84"); SH.set(SH.getCellFromAlias("chg_y"), "-66")
doc.recompute()
print([o.Name for o in doc.Objects if not o.isValid()], doc.ChargePortSpace.Shape.BoundBox, doc.PowerSwitchSpace.Shape.BoundBox, check_body(doc.Shell_RearRight))
doc.save()
