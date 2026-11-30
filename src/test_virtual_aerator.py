
from virtual_aerator import VirtualAerator

aerator = VirtualAerator()

print("\n===== INITIAL STATUS =====")
print(aerator.get_status())

print("\n===== ACTIVATE AERATOR =====")
aerator.activate("Persistent low DO safety override")

print("\n===== CHECK STATUS =====")
print(aerator.get_status())

print("\n===== ACTIVATE AGAIN =====")
aerator.activate("Repeated safety signal")

print("\n===== DEACTIVATE AERATOR =====")
aerator.deactivate("Recovery condition")

print("\n===== FINAL STATUS =====")
print(aerator.get_status())
