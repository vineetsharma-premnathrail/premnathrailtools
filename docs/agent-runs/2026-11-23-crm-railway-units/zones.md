# Indian Railway zones and divisions (owner's list, 2026-11-23) - seed data source

| Code | Zone | HQ | Divisions |
|---|---|---|---|
| SR | Southern Railway | Chennai | Chennai, Madurai, Palakkad, Salem, Tiruchchirappalli, Thiruvananthapuram |
| CR | Central Railway | Mumbai | Mumbai, Bhusawal, Nagpur, Pune, Solapur |
| WR | Western Railway | Mumbai | Mumbai Central, Ahmedabad, Bhavnagar, Rajkot, Ratlam, Vadodara |
| ER | Eastern Railway | Kolkata | Asansol, Howrah, Malda, Sealdah |
| NER | North Eastern Railway | Gorakhpur | Izzatnagar, Lucknow, Varanasi |
| NR | Northern Railway | New Delhi | Ambala, Delhi, Ferozpur, Lucknow, Moradabad, Jammu |
| SER | South Eastern Railway | Kolkata | Adra, Chakradharpur, Kharagpur, Ranchi |
| NFR | Northeast Frontier Railway | Maligaon, Guwahati | Alipurduar, Katihar, Lumding, Rangiya, Tinsukia |
| SCR | South Central Railway | Secunderabad | Secunderabad, Hyderabad, Nanded |
| ECR | East Central Railway | Hajipur | Danapur, Dhanbad, Pt. Deen Dayal Upadhyaya, Samastipur, Sonpur |
| NWR | North Western Railway | Jaipur | Ajmer, Bikaner, Jaipur, Jodhpur |
| ECoR | East Coast Railway | Bhubaneswar | Khurda Road, Sambalpur, Rayagada |
| NCR | North Central Railway | Prayagraj | Prayagraj, Agra, Jhansi |
| SECR | South East Central Railway | Bilaspur | Bilaspur, Nagpur, Raipur |
| SWR | South Western Railway | Hubballi | Bengaluru, Hubballi, Mysuru |
| WCR | West Central Railway | Jabalpur | Bhopal, Jabalpur, Kota |
| MRK | Metro Railway, Kolkata | Kolkata | (none) |
| SCoR | South Coast Railway | Visakhapatnam | Guntakal, Guntur, Vijayawada, Visakhapatnam |

Notes: the same division name exists in two zones (Nagpur: CR + SECR; Lucknow: NR + NER; Mumbai: CR,
Mumbai Central: WR) - a division is always identified by zone + name, never by name alone.
Existing RAILWAY_ZONES constant (frontend/src/components/crm/constants.ts) lacks SECR and SCoR.
