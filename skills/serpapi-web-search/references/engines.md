# SerpApi engine catalog

Snapshot of 165 SerpApi engines. Prefer `_light` variants for faster, smaller responses. Read the selected engine's MCP resource or linked docs for conditional requirements and optional parameters. A dash means no unconditional input besides engine and authentication.

Engines, required inputs, and counts are refreshed from the SerpApi Playground by `scripts/refresh_engine_catalog.py` in the source repository. Descriptions and result mappings are curated. Discover newer engines through [the live documentation index](https://serpapi.com/llms.txt).

## Airbnb (1 engine)

| Engine | Description | Required inputs |
|---|---|---|
| [`airbnb`](https://serpapi.com/airbnb-search-api.md) | Airbnb Search API | — |

## Amazon (5 engines)

| Engine | Description | Required inputs |
|---|---|---|
| [`amazon`](https://serpapi.com/amazon-search-api.md) | Amazon product search | — |
| [`amazon_autocomplete`](https://serpapi.com/amazon-autocomplete-api.md) | Amazon autocomplete suggestions | k |
| [`amazon_fresh`](https://serpapi.com/amazon-fresh-api.md) | Amazon Fresh API | delivery_zip |
| [`amazon_product`](https://serpapi.com/amazon-product-api.md) | Amazon product details | asin |
| [`amazon_promotion`](https://serpapi.com/amazon-promotion-api.md) | Amazon Promotion API | promotion_id |

## Apple (5 engines)

| Engine | Description | Required inputs |
|---|---|---|
| [`apple_app_store`](https://serpapi.com/apple-app-store.md) | Apple App Store results | term |
| [`apple_maps`](https://serpapi.com/apple-maps-api.md) | Apple Maps local search | query |
| [`apple_maps_places`](https://serpapi.com/apple-maps-places-api.md) | Apple Maps Places details | muid |
| [`apple_product`](https://serpapi.com/apple-product.md) | Apple App Store product details | product_id |
| [`apple_reviews`](https://serpapi.com/apple-reviews.md) | Apple App Store reviews | product_id |

## Autozone (2 engines)

| Engine | Description | Required inputs |
|---|---|---|
| [`autozone`](https://serpapi.com/autozone-search-api.md) | AutoZone Search API | q |
| [`autozone_product`](https://serpapi.com/autozone-product-api.md) | AutoZone Product API | product_id |

## Baidu (3 engines)

| Engine | Description | Required inputs |
|---|---|---|
| [`baidu`](https://serpapi.com/baidu-search-api.md) | Baidu Search results | q |
| [`baidu_maps`](https://serpapi.com/baidu-maps-api.md) | Baidu Maps API | q |
| [`baidu_news`](https://serpapi.com/baidu-news-api.md) | Baidu News search | q |

## Bing (9 engines)

| Engine | Description | Required inputs |
|---|---|---|
| [`bing`](https://serpapi.com/bing-search-api.md) | Main Bing Search results | q |
| [`bing_copilot`](https://serpapi.com/bing-copilot-api.md) | Bing Copilot results | q |
| [`bing_images`](https://serpapi.com/bing-images-api.md) | Bing Images search | q |
| [`bing_maps`](https://serpapi.com/bing-maps-api.md) | Bing Maps search | q |
| [`bing_news`](https://serpapi.com/bing-news-api.md) | Bing News search | q |
| [`bing_product`](https://serpapi.com/bing-product-api.md) | Bing Product results | product_token |
| [`bing_reverse_image`](https://serpapi.com/bing-reverse-image-api.md) | Bing reverse image search | image_url |
| [`bing_shopping`](https://serpapi.com/bing-shopping-api.md) | Bing Shopping search | q |
| [`bing_videos`](https://serpapi.com/bing-videos-api.md) | Bing Videos search | q |

## Booking (1 engine)

| Engine | Description | Required inputs |
|---|---|---|
| [`booking`](https://serpapi.com/booking-search-api.md) | Booking.com Search API | q |

## Brave (4 engines)

| Engine | Description | Required inputs |
|---|---|---|
| [`brave`](https://serpapi.com/brave-search-api.md) | Brave Search API | q |
| [`brave_ai_mode`](https://serpapi.com/brave-ai-mode-api.md) | Brave AI Mode search | q |
| [`brave_images`](https://serpapi.com/brave-images-api.md) | Brave Images API | q |
| [`brave_videos`](https://serpapi.com/brave-videos-api.md) | Brave Videos API | q |

## Doordash (1 engine)

| Engine | Description | Required inputs |
|---|---|---|
| [`doordash`](https://serpapi.com/doordash-search-api.md) | DoorDash Search API | address, q |

## Duck (1 engine)

| Engine | Description | Required inputs |
|---|---|---|
| [`duck_ai`](https://serpapi.com/duck-ai-api.md) | Duck AI API | q |

## Duckduckgo (6 engines)

| Engine | Description | Required inputs |
|---|---|---|
| [`duckduckgo`](https://serpapi.com/duckduckgo-search-api.md) | Main DuckDuckGo Search results | q |
| [`duckduckgo_images`](https://serpapi.com/duckduckgo-images-api.md) | DuckDuckGo Images API | q |
| [`duckduckgo_light`](https://serpapi.com/duckduckgo-light-api.md) | Fast DuckDuckGo Search results | q |
| [`duckduckgo_maps`](https://serpapi.com/duckduckgo-maps-api.md) | DuckDuckGo Maps results | q |
| [`duckduckgo_news`](https://serpapi.com/duckduckgo-news-api.md) | DuckDuckGo News results | q |
| [`duckduckgo_shopping`](https://serpapi.com/duckduckgo-shopping-api.md) | DuckDuckGo Shopping API | q |

## Ebay (3 engines)

| Engine | Description | Required inputs |
|---|---|---|
| [`ebay`](https://serpapi.com/ebay-search-api.md) | eBay product search | _nkw |
| [`ebay_product`](https://serpapi.com/ebay-product-api.md) | eBay product details | product_id |
| [`ebay_seller`](https://serpapi.com/ebay-seller-api.md) | eBay seller details and products | seller_id, type |

## Eventbrite (1 engine)

| Engine | Description | Required inputs |
|---|---|---|
| [`eventbrite`](https://serpapi.com/eventbrite-search-api.md) | Eventbrite Search API | — |

## Extract (1 engine)

| Engine | Description | Required inputs |
|---|---|---|
| [`extract`](https://serpapi.com/extract-api.md) | Extract API | url |

## Facebook (2 engines)

| Engine | Description | Required inputs |
|---|---|---|
| [`facebook_marketplace`](https://serpapi.com/facebook-marketplace-api.md) | Facebook Marketplace API | — |
| [`facebook_profile`](https://serpapi.com/facebook-profile-api.md) | Facebook public profile data | profile_id |

## Flightradar24 (1 engine)

| Engine | Description | Required inputs |
|---|---|---|
| [`flightradar24`](https://serpapi.com/flightradar24-api.md) | Flightradar24 API | — |

## Glassdoor (3 engines)

| Engine | Description | Required inputs |
|---|---|---|
| [`glassdoor_companies`](https://serpapi.com/glassdoor-companies-api.md) | Glassdoor Companies API | — |
| [`glassdoor_jobs`](https://serpapi.com/glassdoor-jobs-api.md) | Glassdoor Jobs API | — |
| [`glassdoor_reviews`](https://serpapi.com/glassdoor-reviews-api.md) | Glassdoor Reviews API | employer_id |

## Google (72 engines)

| Engine | Description | Required inputs |
|---|---|---|
| [`google`](https://serpapi.com/search-api.md) | Main Google Search results | q |
| [`google_about_this_result`](https://serpapi.com/google-about-this-result) | Google "About This Result" feature data | — |
| [`google_ads`](https://serpapi.com/google-ads-api.md) | Google Ads keyword-level sponsored results (higher rate than Google Search) | location, q |
| [`google_ads_transparency_center`](https://serpapi.com/google-ads-transparency-center-api.md) | Google Ads Transparency Center — lookup by advertiser | — |
| [`google_ads_transparency_center_ad_details`](https://serpapi.com/google-ads-transparency-center-ad-details) | Individual ad creative details | advertiser_id, creative_id |
| [`google_ai_mode`](https://serpapi.com/google-ai-mode-api.md) | Google AI-powered search mode | q |
| [`google_ai_overview`](https://serpapi.com/google-ai-overview-api.md) | Google AI Overview results | page_token |
| [`google_autocomplete`](https://serpapi.com/google-autocomplete-api.md) | Google search autocomplete suggestions | q |
| [`google_books`](https://serpapi.com/google-books-api.md) | Google Books API | q |
| [`google_event_details`](https://serpapi.com/google-event-details-api) | Google event details | event_token |
| [`google_events`](https://serpapi.com/google-events-api.md) | Google Events search | q |
| [`google_finance`](https://serpapi.com/google-finance-api.md) | Google Finance stock/market data | q |
| [`google_finance_autocomplete`](https://serpapi.com/google-finance-autocomplete-api.md) | Google Finance Autocomplete API | q |
| [`google_finance_markets`](https://serpapi.com/google-finance-markets.md) | Google Finance market overview | trend |
| [`google_flights`](https://serpapi.com/google-flights-api.md) | Google Flights search | — |
| [`google_flights_autocomplete`](https://serpapi.com/google-flights-autocomplete-api.md) | Google Flights Autocomplete API | q |
| [`google_flights_calendar`](https://serpapi.com/google-flights-calendar-api.md) | Google Flights Calendar API | arrival_id, departure_id |
| [`google_flights_deals`](https://serpapi.com/google-flights-deals-api.md) | Google Flights deal discovery (no fixed route) | — |
| [`google_forums`](https://serpapi.com/google-forums-api.md) | Google Forums results | q |
| [`google_gemini`](https://serpapi.com/google-gemini-api.md) | Google Gemini API | q |
| [`google_hotels`](https://serpapi.com/google-hotels-api.md) | Google Hotels search | check_in_date, check_out_date, q |
| [`google_hotels_autocomplete`](https://serpapi.com/google-hotels-autocomplete-api.md) | Google Hotels autocomplete suggestions | q |
| [`google_hotels_photos`](https://serpapi.com/google-hotels-photos-api.md) | Google Hotels Photos API | property_token |
| [`google_hotels_price_calendar`](https://serpapi.com/google-hotels-price-calendar-api.md) | Google Hotels Price Calendar API | end_date, property_token, start_date |
| [`google_hotels_reviews`](https://serpapi.com/google-hotels-reviews-api.md) | Google Hotels Reviews API | property_token |
| [`google_images`](https://serpapi.com/google-images-api.md) | Google Images search | q |
| [`google_images_light`](https://serpapi.com/google-images-light-api.md) | Fast Google Images results | q |
| [`google_images_related_content`](https://serpapi.com/google-images-related-content-api.md) | Related content for Google Images | related_content_id |
| [`google_immersive_product`](https://serpapi.com/google-immersive-product-api.md) | Google Immersive Product results | page_token |
| [`google_jobs`](https://serpapi.com/google-jobs-api.md) | Google for Jobs search | q |
| [`google_jobs_listing`](https://serpapi.com/google-jobs-listing-api) | Detailed Google Jobs listing | q |
| [`google_lens`](https://serpapi.com/google-lens-api.md) | Google Lens visual search | type, url |
| [`google_light`](https://serpapi.com/google-light-api.md) | Fast, essential Google Search results | q |
| [`google_local`](https://serpapi.com/google-local-api.md) | Google Local results | q |
| [`google_local_services`](https://serpapi.com/google-local-services-api.md) | Google Local Services results | data_cid, q |
| [`google_maps`](https://serpapi.com/google-maps-api.md) | Google Maps search | type |
| [`google_maps_autocomplete`](https://serpapi.com/google-maps-autocomplete-api.md) | Google Maps autocomplete suggestions | ll, q |
| [`google_maps_contributor_reviews`](https://serpapi.com/google-maps-contributor-reviews-api.md) | Google Maps Contributor Reviews API | contributor_id |
| [`google_maps_directions`](https://serpapi.com/google-maps-directions-api.md) | Directions from Google Maps | — |
| [`google_maps_photo_meta`](https://serpapi.com/google-maps-photo-meta-api) | Metadata for Google Maps photos | data_id |
| [`google_maps_photos`](https://serpapi.com/google-maps-photos-api.md) | Photos for a Google Maps place | data_id |
| [`google_maps_posts`](https://serpapi.com/google-maps-posts-api.md) | Posts for a Google Maps place | data_id |
| [`google_maps_reviews`](https://serpapi.com/google-maps-reviews-api.md) | Reviews for a Google Maps place | — |
| [`google_news`](https://serpapi.com/google-news-api.md) | Google News results | — |
| [`google_news_light`](https://serpapi.com/google-news-light-api.md) | Fast Google News results | q |
| [`google_patents`](https://serpapi.com/google-patents-api.md) | Google Patents results | — |
| [`google_patents_details`](https://serpapi.com/google-patents-details-api.md) | Individual patent details | patent_id |
| [`google_play`](https://serpapi.com/google-play-api.md) | Google Play Store results | — |
| [`google_play_books`](https://serpapi.com/google-play-books.md) | Google Play Books search | — |
| [`google_play_games`](https://serpapi.com/google-play-games.md) | Google Play Games search | — |
| [`google_play_movies`](https://serpapi.com/google-play-movies.md) | Google Play Movies search | — |
| [`google_play_product`](https://serpapi.com/google-play-product-api.md) | Google Play product details | product_id, store |
| [`google_product`](https://serpapi.com/google-product-api.md) | Google Product API | — |
| [`google_related_questions`](https://serpapi.com/google-related-questions-api.md) | Google "People Also Ask" questions | next_page_token |
| [`google_reverse_image`](https://serpapi.com/google-reverse-image.md) | Google reverse image search | image_url |
| [`google_scholar`](https://serpapi.com/google-scholar-api.md) | Google Scholar results | q |
| [`google_scholar_author`](https://serpapi.com/google-scholar-author-api.md) | Google Scholar author profile | author_id |
| [`google_scholar_case_law`](https://serpapi.com/google-scholar-case-law-api.md) | Google Scholar case law details | case_id |
| [`google_scholar_cite`](https://serpapi.com/google-scholar-cite-api) | Google Scholar citation details | q |
| [`google_shopping`](https://serpapi.com/google-shopping-api.md) | Google Shopping product search | q |
| [`google_shopping_filters`](https://serpapi.com/google-shopping-filters-api) | Google Shopping filters and facets | q |
| [`google_shopping_light`](https://serpapi.com/google-shopping-light-api.md) | Fast Google Shopping results | q |
| [`google_short_videos`](https://serpapi.com/google-short-videos-api.md) | Google Short Videos (Shorts/TikTok style) | q |
| [`google_sports`](https://serpapi.com/google-sports-api.md) | Google Sports games, leagues, and teams | kgmid, sp, type |
| [`google_translate`](https://serpapi.com/google-translate-api.md) | Google Translate API | from, text, to |
| [`google_travel_explore`](https://serpapi.com/google-travel-explore-api.md) | Google Travel Explore destinations | departure_id |
| [`google_trends`](https://serpapi.com/google-trends-api.md) | Google Trends results | q |
| [`google_trends_autocomplete`](https://serpapi.com/google-trends-autocomplete.md) | Google Trends Autocomplete API | q |
| [`google_trends_news`](https://serpapi.com/google-trends-news) | Google Trends news articles | page_token |
| [`google_trends_trending_now`](https://serpapi.com/google-trends-trending-now.md) | Google Trends trending searches | geo |
| [`google_videos`](https://serpapi.com/google-videos-api.md) | Google Videos search | q |
| [`google_videos_light`](https://serpapi.com/google-videos-light-api.md) | Fast Google Videos results | q |

## Home (3 engines)

| Engine | Description | Required inputs |
|---|---|---|
| [`home_depot`](https://serpapi.com/home-depot-search-api.md) | Home Depot product search | q |
| [`home_depot_product`](https://serpapi.com/home-depot-product.md) | Home Depot product details | — |
| [`home_depot_product_reviews`](https://serpapi.com/home-depot-product-reviews.md) | The Home Depot Reviews API | product_id |

## Indeed (1 engine)

| Engine | Description | Required inputs |
|---|---|---|
| [`indeed_jobs`](https://serpapi.com/indeed-jobs-api.md) | Indeed Jobs API | q |

## Instagram (2 engines)

| Engine | Description | Required inputs |
|---|---|---|
| [`instagram_popular`](https://serpapi.com/instagram-popular-api.md) | Instagram Popular API | keyword |
| [`instagram_profile`](https://serpapi.com/instagram-profile-api.md) | Instagram public profile data | profile_id |

## Meta (1 engine)

| Engine | Description | Required inputs |
|---|---|---|
| [`meta_ad_library`](https://serpapi.com/meta-ad-library-api.md) | Meta Ad Library API | — |

## Napa (1 engine)

| Engine | Description | Required inputs |
|---|---|---|
| [`napa`](https://serpapi.com/napa-search-api.md) | NAPA Search API | q |

## Naver (4 engines)

| Engine | Description | Required inputs |
|---|---|---|
| [`naver`](https://serpapi.com/naver-search-api.md) | Naver Search results | query |
| [`naver_ai_mode`](https://serpapi.com/naver-ai-mode-api.md) | Naver AI Mode API | query |
| [`naver_ai_overview`](https://serpapi.com/naver-ai-overview-api.md) | Naver AI Overview results | — |
| [`naver_maps`](https://serpapi.com/naver-maps-api.md) | Naver Maps API | query |

## Open (1 engine)

| Engine | Description | Required inputs |
|---|---|---|
| [`open_table_reviews`](https://serpapi.com/open-table-reviews-api.md) | OpenTable Reviews API | rid |

## Pinterest (1 engine)

| Engine | Description | Required inputs |
|---|---|---|
| [`pinterest`](https://serpapi.com/pinterest-search-api.md) | Pinterest Search API | q |

## Search (1 engine)

| Engine | Description | Required inputs |
|---|---|---|
| [`search_index`](https://serpapi.com/search-index-api.md) | SerpApi's own LLM-first web index (preview) | q |

## Target (1 engine)

| Engine | Description | Required inputs |
|---|---|---|
| [`target`](https://serpapi.com/target-search-api.md) | Target Search API | q |

## Tiktok (2 engines)

| Engine | Description | Required inputs |
|---|---|---|
| [`tiktok_discover`](https://serpapi.com/tiktok-discover-api.md) | TikTok Discover API | q |
| [`tiktok_shop`](https://serpapi.com/tiktok-shop-api.md) | TikTok Shop API | q |

## Trader (2 engines)

| Engine | Description | Required inputs |
|---|---|---|
| [`trader_joes`](https://serpapi.com/trader-joes-search-api.md) | Trader Joe's Search API | q |
| [`trader_joes_product`](https://serpapi.com/trader-joes-product-api.md) | Trader Joe's Product API | product_id |

## Tripadvisor (3 engines)

| Engine | Description | Required inputs |
|---|---|---|
| [`tripadvisor`](https://serpapi.com/tripadvisor-search-api.md) | Tripadvisor results | q |
| [`tripadvisor_place`](https://serpapi.com/tripadvisor-place-api.md) | Tripadvisor place details | place_id |
| [`tripadvisor_reviews`](https://serpapi.com/tripadvisor-reviews-api.md) | Tripadvisor place reviews | place_id |

## Walmart (5 engines)

| Engine | Description | Required inputs |
|---|---|---|
| [`walmart`](https://serpapi.com/walmart-search-api.md) | Walmart product search | query |
| [`walmart_product`](https://serpapi.com/walmart-product-api.md) | Walmart product details | product_id |
| [`walmart_product_reviews`](https://serpapi.com/walmart-product-reviews-api.md) | Walmart Reviews API | product_id |
| [`walmart_product_sellers`](https://serpapi.com/walmart-product-sellers-api) | Walmart product sellers | product_id, store_id |
| [`walmart_seller`](https://serpapi.com/walmart-seller-api.md) | Walmart Seller API | catalog_seller_id |

## Yahoo (5 engines)

| Engine | Description | Required inputs |
|---|---|---|
| [`yahoo`](https://serpapi.com/yahoo-search-api.md) | Yahoo! Search results | p |
| [`yahoo_images`](https://serpapi.com/yahoo-images-api.md) | Yahoo! Images results | p |
| [`yahoo_shopping`](https://serpapi.com/yahoo-shopping-search-api.md) | Yahoo! Shopping results | p |
| [`yahoo_trends`](https://serpapi.com/yahoo-trends-api.md) | Yahoo! Trends API | — |
| [`yahoo_videos`](https://serpapi.com/yahoo-videos-api.md) | Yahoo! Videos results | p |

## Yandex (3 engines)

| Engine | Description | Required inputs |
|---|---|---|
| [`yandex`](https://serpapi.com/yandex-search-api.md) | Yandex Search results | text |
| [`yandex_images`](https://serpapi.com/yandex-images-api.md) | Yandex Images results | text |
| [`yandex_videos`](https://serpapi.com/yandex-videos-api.md) | Yandex Videos search | text |

## Yelp (3 engines)

| Engine | Description | Required inputs |
|---|---|---|
| [`yelp`](https://serpapi.com/yelp-search-api.md) | Yelp business search | find_loc |
| [`yelp_place`](https://serpapi.com/yelp-place.md) | Yelp business details | place_id |
| [`yelp_reviews`](https://serpapi.com/yelp-reviews-api.md) | Yelp Reviews API | place_id |

## Youtube (4 engines)

| Engine | Description | Required inputs |
|---|---|---|
| [`youtube`](https://serpapi.com/youtube-search-api.md) | YouTube Search results | search_query |
| [`youtube_channel`](https://serpapi.com/youtube-channel-api.md) | YouTube channel content | — |
| [`youtube_video`](https://serpapi.com/youtube-video-api.md) | YouTube video details | — |
| [`youtube_video_transcript`](https://serpapi.com/youtube-video-transcript.md) | YouTube Video Transcript API | v |

## Zillow (1 engine)

| Engine | Description | Required inputs |
|---|---|---|
| [`zillow`](https://serpapi.com/zillow-search-api.md) | Zillow property search | — |

## Result Key by Engine

| Engine Category | Result Key |
|:---|:---|
| Web (`google_light`, `google`, `bing`, `duckduckgo`) | `organic_results` |
| News (`google_news_light`, `duckduckgo_news`) | `news_results` |
| Bing News (`bing_news`) | `organic_results` |
| Images (`google_images_light`, `google_images`) | `images_results` |
| Shopping (`google_shopping_light`, `google_shopping`) | `shopping_results` |
| Product search (`amazon`, `walmart`, `ebay`) | `organic_results` |
| eBay seller (`ebay_seller`) | `seller_results`, `product_results` |
| Jobs (`google_jobs`) | `jobs_results` |
| Maps (`google_maps`) — list | `local_results` |
| Maps (`google_maps`) — single place | `place_results` |
| Maps Reviews (`google_maps_reviews`) | `reviews` |
| Videos (`google_videos_light`) | `video_results` |
| YouTube (`youtube`) | `video_results` |
| Extract (`extract`) | `markdown`, `page_information` |
| Scholar (`google_scholar`) | `organic_results` |
| Flights (`google_flights`) | `best_flights`, `other_flights` |
| Finance (`google_finance`) | `summary`, `graph`, `news_results` |
| Hotels (`google_hotels`) | `properties` |
| Trends (`google_trends`) | `interest_over_time`, `interest_by_region`, `related_queries`, or `related_topics`, selected by `data_type` |
| Sports (`google_sports`) | `game_results`, `league_results`, `team_results` (by `type`) |
| Walmart reviews (`walmart_product_reviews`) | `reviews` |
| App Store (`apple_app_store`) | `organic_results` |
| Search Index (`search_index`) | `organic_results` |
