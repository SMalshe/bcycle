# Task dependency map

An arrow means the first task has to be done before the second one can be finished. Thick borders mark the longest chain, counted in steps, not hours. A delay there is the most likely to delay the launch.

```mermaid
flowchart TD
  subgraph W0["Week 1"]
    S1["Sharvin: Create the repo, first deployment"]
    A1["Akshaj: Make the demo data"]
    N1["Alina: Check BCycle's terms"]
    L1["Leonard: Set up, make a small change"]
  end
  subgraph W1["Weeks 2-3"]
    S2["Sharvin: Build the prediction API"]
    S3["Sharvin: Turn on automatic tests"]
    A2["Akshaj: Build the clean data table"]
    A3["Akshaj: Train the bike model"]
    N3["Alina: Write the first API tests"]
    N2["Alina: Report when stations run empty"]
    L2["Leonard: Mockups and design file"]
    L3["Leonard: Make the About page"]
  end
  subgraph W2["Week 4"]
    S4["Sharvin: Build the main page, demo day"]
    A4["Akshaj: Load the bike model in the API"]
    N4["Alina: Database and limited login"]
    L4["Leonard: Link the About page, try the app"]
    L8["Leonard: Start the weekly app test"]
  end
  subgraph W3["Weeks 5-6"]
    S5["Sharvin: Cache answers, limit visitors"]
    S6["Sharvin: Train the dock model"]
    S7["Sharvin: Build 'Return a bike'"]
    S8["Sharvin: Launch the collector"]
    A5["Akshaj: Check for weak spots"]
    A6["Akshaj: Review the dock model"]
    N5["Alina: Write the collector"]
    N6["Alina: Test returns and failures"]
    L5["Leonard: Design the main page"]
  end
  subgraph W4["Week 7"]
    A7["Akshaj: Write the accuracy API"]
    N7["Alina: Test the accuracy API"]
    N8["Alina: Set up email alerts"]
    L9["Leonard: Build the accuracy page"]
    L6["Leonard: Watch 5 people use the app"]
  end
  subgraph W5["Week 8"]
    S9["Sharvin: Make the final dock model"]
    S10["Sharvin: Security check and release"]
    A8["Akshaj: Make the final bike model"]
    N9["Alina: Check the collector, write notes"]
    L7["Leonard: Finish the design, README"]
    L10["Leonard: Write the launch post and demo"]
  end
  S1 --> A1
  S1 --> L1
  A1 --> S2
  N3 --> S3
  S1 --> A2
  A2 --> A3
  S2 --> N3
  A1 --> N2
  A2 --> N2
  L1 --> L2
  L1 --> L3
  A4 --> S4
  L2 --> S4
  A3 --> A4
  S2 --> A4
  S4 --> L4
  L3 --> L4
  S2 --> S5
  A4 --> S6
  S4 --> S7
  S6 --> S7
  N5 --> S8
  A3 --> A5
  N2 --> A5
  S6 --> A6
  A4 --> N5
  N4 --> N5
  S5 --> N6
  S7 --> N6
  S4 --> L8
  S7 --> L5
  A4 --> A7
  A7 --> N7
  A7 --> N8
  S8 --> N8
  A7 --> L9
  L4 --> L9
  L5 --> L6
  A6 --> S9
  A5 --> S9
  A8 --> S10
  S9 --> S10
  N1 --> S10
  N6 --> S10
  N7 --> S10
  N8 --> S10
  N9 --> S10
  L7 --> S10
  S3 --> S10
  A5 --> A8
  S8 --> N9
  L6 --> L7
  L9 --> L7
  L5 --> L10
  L9 --> L10
  classDef chain stroke-width:4px
  class A1,A2,A3,A4,L5,L6,L7,S1,S10,S2,S4,S6,S7 chain
```

## Week 1

| Who | Task | Needs first | Unblocks |
|---|---|---|---|
| Sharvin | **Create the repo, first deployment** | Nothing | Akshaj: Make the demo data<br>Leonard: Set up, make a small change<br>Akshaj: Build the clean data table |
| Akshaj | **Make the demo data** | Sharvin: Create the repo, first deployment | Sharvin: Build the prediction API<br>Alina: Report when stations run empty |
| Alina | Check BCycle's terms | Nothing | Sharvin: Security check and release |
| Leonard | Set up, make a small change | Sharvin: Create the repo, first deployment | Leonard: Mockups and design file<br>Leonard: Make the About page |

## Weeks 2-3

| Who | Task | Needs first | Unblocks |
|---|---|---|---|
| Sharvin | **Build the prediction API** | Akshaj: Make the demo data | Alina: Write the first API tests<br>Akshaj: Load the bike model in the API<br>Sharvin: Cache answers, limit visitors |
| Sharvin | Turn on automatic tests | Alina: Write the first API tests | Sharvin: Security check and release |
| Akshaj | **Build the clean data table** | Sharvin: Create the repo, first deployment | Akshaj: Train the bike model<br>Alina: Report when stations run empty |
| Akshaj | **Train the bike model** | Akshaj: Build the clean data table | Akshaj: Load the bike model in the API<br>Akshaj: Check for weak spots |
| Alina | Write the first API tests | Sharvin: Build the prediction API | Sharvin: Turn on automatic tests |
| Alina | Report when stations run empty | Akshaj: Make the demo data<br>Akshaj: Build the clean data table | Akshaj: Check for weak spots |
| Leonard | Mockups and design file | Leonard: Set up, make a small change | Sharvin: Build the main page, demo day |
| Leonard | Make the About page | Leonard: Set up, make a small change | Leonard: Link the About page, try the app |

## Week 4

| Who | Task | Needs first | Unblocks |
|---|---|---|---|
| Sharvin | **Build the main page, demo day** | Akshaj: Load the bike model in the API<br>Leonard: Mockups and design file | Leonard: Link the About page, try the app<br>Sharvin: Build "Return a bike"<br>Leonard: Start the weekly app test |
| Akshaj | **Load the bike model in the API** | Akshaj: Train the bike model<br>Sharvin: Build the prediction API | Sharvin: Build the main page, demo day<br>Sharvin: Train the dock model<br>Alina: Write the collector<br>Akshaj: Write the accuracy API |
| Alina | Database and limited login | Nothing | Alina: Write the collector |
| Leonard | Link the About page, try the app | Sharvin: Build the main page, demo day<br>Leonard: Make the About page | Leonard: Build the accuracy page |
| Leonard | Start the weekly app test | Sharvin: Build the main page, demo day | Nothing |

## Weeks 5-6

| Who | Task | Needs first | Unblocks |
|---|---|---|---|
| Sharvin | Cache answers, limit visitors | Sharvin: Build the prediction API | Alina: Test returns and failures |
| Sharvin | **Train the dock model** | Akshaj: Load the bike model in the API | Sharvin: Build "Return a bike"<br>Akshaj: Review the dock model |
| Sharvin | **Build "Return a bike"** | Sharvin: Build the main page, demo day<br>Sharvin: Train the dock model | Alina: Test returns and failures<br>Leonard: Design the main page |
| Sharvin | Launch the collector | Alina: Write the collector | Alina: Set up email alerts<br>Alina: Check the collector, write notes |
| Akshaj | Check for weak spots | Akshaj: Train the bike model<br>Alina: Report when stations run empty | Sharvin: Make the final dock model<br>Akshaj: Make the final bike model |
| Akshaj | Review the dock model | Sharvin: Train the dock model | Sharvin: Make the final dock model |
| Alina | Write the collector | Akshaj: Load the bike model in the API<br>Alina: Database and limited login | Sharvin: Launch the collector |
| Alina | Test returns and failures | Sharvin: Cache answers, limit visitors<br>Sharvin: Build "Return a bike" | Sharvin: Security check and release |
| Leonard | **Design the main page** | Sharvin: Build "Return a bike" | Leonard: Watch 5 people use the app<br>Leonard: Write the launch post and demo |

## Week 7

| Who | Task | Needs first | Unblocks |
|---|---|---|---|
| Akshaj | Write the accuracy API | Akshaj: Load the bike model in the API | Alina: Test the accuracy API<br>Alina: Set up email alerts<br>Leonard: Build the accuracy page |
| Alina | Test the accuracy API | Akshaj: Write the accuracy API | Sharvin: Security check and release |
| Alina | Set up email alerts | Akshaj: Write the accuracy API<br>Sharvin: Launch the collector | Sharvin: Security check and release |
| Leonard | Build the accuracy page | Akshaj: Write the accuracy API<br>Leonard: Link the About page, try the app | Leonard: Finish the design, README<br>Leonard: Write the launch post and demo |
| Leonard | **Watch 5 people use the app** | Leonard: Design the main page | Leonard: Finish the design, README |

## Week 8

| Who | Task | Needs first | Unblocks |
|---|---|---|---|
| Sharvin | Make the final dock model | Akshaj: Review the dock model<br>Akshaj: Check for weak spots | Sharvin: Security check and release |
| Sharvin | **Security check and release** | Akshaj: Make the final bike model<br>Sharvin: Make the final dock model<br>Alina: Check BCycle's terms<br>Alina: Test returns and failures<br>Alina: Test the accuracy API<br>Alina: Set up email alerts<br>Alina: Check the collector, write notes<br>Leonard: Finish the design, README<br>Sharvin: Turn on automatic tests | Nothing |
| Akshaj | Make the final bike model | Akshaj: Check for weak spots | Sharvin: Security check and release |
| Alina | Check the collector, write notes | Sharvin: Launch the collector | Sharvin: Security check and release |
| Leonard | **Finish the design, README** | Leonard: Watch 5 people use the app<br>Leonard: Build the accuracy page | Sharvin: Security check and release |
| Leonard | Write the launch post and demo | Leonard: Design the main page<br>Leonard: Build the accuracy page | Nothing |

Bold tasks are on the longest chain.

## Good to know

- **The main page can start without Leonard's design file.** It works, but looks plain until the file is merged.
- **The dock model can start without Akshaj's weak-spot check.** Sharvin runs that check once it is merged.
- **The launch post does not hold up the release.** It goes out after stations reopen.
- **The accuracy page works without live results.** It shows scores from past data until stations reopen.
- **Weekly package updates, rolling back and the model notes** don't hold up anyone else, so they are not on the map.
