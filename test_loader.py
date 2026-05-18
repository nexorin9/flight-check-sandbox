import sys
import os

# Set the project root (parent of flight-check-sandbox)
proj_root = 'C:/Users/i5/Desktop/Auto/XUNHUAN-MED-CC-AUTORESEARCH/projects/round_029_20260518_130930'
flight_check_dir = os.path.join(proj_root, 'flight-check-sandbox')
os.chdir(flight_check_dir)

# Only keep Python's default paths, add our specific path
sys.path = [p for p in sys.path if 'round_' not in p.replace('\\', '/')]
sys.path.insert(0, flight_check_dir)

# Remove any cached src modules
for k in list(sys.modules.keys()):
    if k.startswith('src') or k == 'src':
        del sys.modules[k]

print('Working in:', os.getcwd())
print('sys.path[0]:', sys.path[0])

# Now import
import src.models as models
print('Has PatientRecord:', hasattr(models, 'PatientRecord'))
print('src.models file:', models.__file__)