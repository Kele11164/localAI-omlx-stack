#!/usr/bin/env python3
import sys,os,unittest
sys.path.insert(0,os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'evals'))
import run_eval as e
class T(unittest.TestCase):
 def test_rules(self):
  self.assertEqual(e.grade_ifeval_ext('one two three four', 'number_words', {'relation':'at least','num_words':4})[0], True)
  self.assertEqual(e.grade_ifeval_ext('one two', 'number_words', {'relation':'at least','num_words':4})[0], False)
  self.assertEqual(e.grade_ifeval_ext('a b c', 'number_words', {'relation':'less than','num_words':3})[0], False)
  self.assertEqual(e.grade_ifeval_ext('* one\n* two', 'bullet_exact', {'num_bullets':2})[0], True)
  self.assertEqual(e.grade_ifeval_ext('* one\n* two', 'bullet_exact', {'num_bullets':1})[0], False)
  self.assertEqual(e.grade_ifeval_ext('a clean answer', 'forbidden_words', {'forbidden_words':['issue']})[0], True)
  self.assertEqual(e.grade_ifeval_ext('a real issue here', 'forbidden_words', {'forbidden_words':['issue']})[0], False)
  self.assertEqual(e.grade_ifeval_ext('The forests hold a riddle', 'keywords_existence', {'keywords':['forests','riddle']})[0], True)
  self.assertEqual(e.grade_ifeval_ext('The forest holds a riddle', 'keywords_existence', {'keywords':['forests','riddle']})[0], False)
if __name__=='__main__': unittest.main()
