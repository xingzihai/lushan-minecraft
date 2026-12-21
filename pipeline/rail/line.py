from pathlib import Path
u=Path('inputs/scenic')
heights=[1112,1112,1112,1112,1101,1095,1087,1087,1085,1079,1073,1066,1060,1053,1053,1045,1045,1045]
def setY(row,y):
 f=row.split(',');f[1]=str(y);return ','.join(f)+'\n'
text=''.join(setY(row,y) for row,y in zip((u/'W1.nodes').read_text().splitlines(),heights, strict=True))
Path('W1.nodes').write_text(text)
Path('W1.trial').write_text('100,1112,-4666,W,D\n68,1112,-4666,W,20\n'+text)
