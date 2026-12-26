import tempfile, unittest
from pathlib import Path
import torch
from hsci.concept_brain.p2 import RelationalInducer,Memory,ambiguity,batch,train,evaluate
import random
class Tests(unittest.TestCase):
 def test_permutation(self):
  torch.manual_seed(1); m=RelationalInducer();s,q,_=batch(random.Random(2),['affine'],4)
  self.assertTrue(torch.allclose(m.predict(s,q),m.predict(s.flip(1),q),atol=1e-6))
 def test_memory_roundtrip(self):
  m=Memory();m.teach('f',[[1,2,3]]);net=RelationalInducer()
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'m.json';m.save(p);n=Memory.load(p)
   self.assertEqual(m.predict(net,'f',[.1,.2]),n.predict(net,'f',[.1,.2]))
 def test_ambiguity(self):
  self.assertEqual(ambiguity([(2,2,4)],[lambda x,y:x+y,lambda x,y:x*y,lambda x,y:x*x],(3,4)),[7,9,12])
 def test_reproducibility(self):
  a=train(7,2,8);b=train(7,2,8)
  self.assertEqual(evaluate(a,n=8),evaluate(b,n=8))
if __name__=='__main__': unittest.main()
