#!/usr/bin/env python3
"""Update publication metadata only (no rendering, no upload)."""
import argparse,json
from pathlib import Path
TITLES={
'la-chica-de-ayer':'La chica de ayer: cómo nació el himno de Nacha Pop | Soul of Songs',
'el-sitio-de-mi-recreo':'El sitio de mi recreo: la historia de Antonio Vega | Soul of Songs',
'let-it-be':'Let It Be: el sueño de Paul McCartney que inspiró a The Beatles',
'stay-jackson-browne':'Stay: de Maurice Williams a Jackson Browne | La historia de la canción',
'i-will-survive':'I Will Survive: la canción que Gloria Gaynor convirtió en un himno',
'layla':'Layla: la historia detrás de la canción de Eric Clapton y Jim Gordon',
'against-all-odds':'Against All Odds: cómo nació la balada de Phil Collins',
'polvo-de-mariposas':'Polvo de mariposas: la historia de la canción de Vanesa Martín',
'hotel-california':'Hotel California: el origen del clásico de Eagles',
'losing-my-religion':'Losing My Religion: lo que realmente significa la canción de R.E.M.',
'bohemian-rhapsody':'Bohemian Rhapsody: cómo Queen construyó una ópera de rock',
'fire-and-rain':'Fire and Rain: lo que vivió James Taylor antes de escribirla',
'both-sides-now':'Both Sides Now: la inspiración que encontró Joni Mitchell',
'aranjuez':'Concierto de Aranjuez: la historia detrás del Adagio de Joaquín Rodrigo',
'mediterraneo':'Mediterráneo: los lugares que inspiraron a Joan Manuel Serrat',
'strange-fruit':'Strange Fruit: el poema de Abel Meeropol que cantó Billie Holiday',
'here-comes-the-sun':'Here Comes the Sun: el día en que George Harrison encontró la canción',
'fast-car':'Fast Car: la historia detrás de la canción de Tracy Chapman',
'suzanne':'Suzanne: la mujer que inspiró la canción de Leonard Cohen',
'hurt':'Hurt: de Trent Reznor a Johnny Cash | La historia de la canción',
}
def main():
 a=argparse.ArgumentParser();a.add_argument('catalog',type=Path);a.add_argument('output',type=Path);args=a.parse_args()
 for e in json.loads(args.catalog.read_text()):
  p=args.output/e['slug']/'upload.json'
  if not p.exists():continue
  m=json.loads(p.read_text());m['title']=TITLES.get(e['slug'],f"{e['title']}: la historia de la canción | Soul of Songs")
  m['tags']=list(dict.fromkeys(m['tags']+['historias de canciones','música e historia','Shorts']))
  assert len(m['title'])<=100 and len(m['description'].encode())<=4800
  p.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
  print(e['slug'],m['title'])
if __name__=='__main__':main()
