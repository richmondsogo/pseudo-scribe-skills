# Instructor Handout Notes (CSC305)

1. Use the exact smoothed RTT equation:
   RTT_est = (1 - a)*RTT_est + a*RTT_sample, with a = 0.125.
   Do not rewrite a as alpha.

2. Goodput definition:
   Application-layer useful bits per second delivered, excluding protocol headers and retransmissions.
