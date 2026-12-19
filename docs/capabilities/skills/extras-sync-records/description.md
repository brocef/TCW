As a user, I have the code I changed compared with my project's capabilities and taxonomy and with the tickets behind the change, so that the records still describe the product when my work is kept in another tracker.

I start the `extras-sync-records` skill by name; an agent does not start it by itself. It shows one table of what it would change, with the source of each row, and asks me about everything that is unclear or contradictory. It writes only the rows I approve, each with the skill that writes one record, and then runs `tcw validate`.

Started with `check`, it shows the same table, writes nothing and asks nothing, so that I can look before I ask for a review.

Where a change belongs to another project of the family, the record is changed in that project, and an override is proposed only where this project differs.
