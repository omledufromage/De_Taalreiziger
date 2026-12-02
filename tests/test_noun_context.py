import sys,pathlib
p=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(p)); sys.path.insert(0, str(p / 'src'))
from taalreiziger.terminal import noun_decision,NOUNS
cases=[
('Op het dorpsplein komen mensen elkaar tegen bij de fontein','bij',None),
('Een wegwijzer bij de toegang','bij',None),
('De bij vliegt rond de boom','bij','de'),
('Er zit een bij op de bloem','bij','de'),
('Ik wil meer informatie','meer',None),
('Het meer is groot','meer','het'),
('Het weer wordt beter','weer','het'),
('Hij is weer thuis','weer',None),
('De weg is lang','weg','de'),
('Ik ga weg','weg',None),
('Ik loop over het pad','pad','het'),
('De pad zit bij de vijver','pad','de'),
('Een grote bij vliegt langs de rivier','bij','de'),
]
for phrase,token,expected in cases:
 words=phrase.split(); i=words.index(token)
 result=noun_decision(words,i)
 actual=result[0] if result else None
 assert actual==expected,(phrase,actual,expected)
print(f'PASS: {len(cases)} terminal noun context regression cases')
