--
-- PostgreSQL database dump
--

\restrict gfhlQRDDY0Tc6rencLImfhTzOsObeEColFN8PaUmyqjhusEs5OQ3ipjn7zZnb1W

-- Dumped from database version 16.10 (Debian 16.10-1.pgdg13+1)
-- Dumped by pg_dump version 16.10 (Debian 16.10-1.pgdg13+1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: an_bookings_by_segment; Type: TABLE; Schema: public; Owner: cs236
--

CREATE TABLE public.an_bookings_by_segment (
    ym text,
    market_segment_type text,
    n_bookings bigint NOT NULL
);


ALTER TABLE public.an_bookings_by_segment OWNER TO cs236;

--
-- Name: an_cancel_rate_by_month; Type: TABLE; Schema: public; Owner: cs236
--

CREATE TABLE public.an_cancel_rate_by_month (
    ym text,
    cancel_rate double precision,
    n_bookings bigint NOT NULL
);


ALTER TABLE public.an_cancel_rate_by_month OWNER TO cs236;

--
-- Name: an_monthly_avgs; Type: TABLE; Schema: public; Owner: cs236
--

CREATE TABLE public.an_monthly_avgs (
    ym text,
    avg_price double precision,
    avg_nights double precision,
    n_bookings bigint NOT NULL
);


ALTER TABLE public.an_monthly_avgs OWNER TO cs236;

--
-- Name: an_revenue_by_month; Type: TABLE; Schema: public; Owner: cs236
--

CREATE TABLE public.an_revenue_by_month (
    ym text,
    total_revenue_proxy double precision,
    n_bookings bigint NOT NULL
);


ALTER TABLE public.an_revenue_by_month OWNER TO cs236;

--
-- Name: an_seasonality_winner; Type: TABLE; Schema: public; Owner: cs236
--

CREATE TABLE public.an_seasonality_winner (
    ym text,
    total_revenue_proxy double precision,
    n_bookings bigint NOT NULL
);


ALTER TABLE public.an_seasonality_winner OWNER TO cs236;

--
-- Name: clean_customer_reservations; Type: TABLE; Schema: public; Owner: cs236
--

CREATE TABLE public.clean_customer_reservations (
    booking_id text,
    hotel text,
    country text,
    arrival_year integer,
    arrival_month_num integer,
    arrival_day_of_month integer,
    stays_in_weekend_nights integer,
    stays_in_week_nights integer,
    lead_time integer,
    market_segment_type text,
    avg_price_per_room double precision,
    booking_status_int integer,
    source text
);


ALTER TABLE public.clean_customer_reservations OWNER TO cs236;

--
-- Name: clean_hotel_booking; Type: TABLE; Schema: public; Owner: cs236
--

CREATE TABLE public.clean_hotel_booking (
    booking_id text,
    hotel text,
    country text,
    arrival_year integer,
    arrival_month_num integer,
    arrival_day_of_month integer,
    stays_in_weekend_nights integer,
    stays_in_week_nights integer,
    lead_time integer,
    market_segment_type text,
    avg_price_per_room double precision,
    booking_status_int integer,
    source text
);


ALTER TABLE public.clean_hotel_booking OWNER TO cs236;

--
-- Name: unified_reservations; Type: TABLE; Schema: public; Owner: cs236
--

CREATE TABLE public.unified_reservations (
    booking_id text,
    hotel text,
    country text,
    arrival_year integer,
    arrival_month_num integer,
    arrival_day_of_month integer,
    stays_in_weekend_nights integer,
    stays_in_week_nights integer,
    lead_time integer,
    market_segment_type text,
    avg_price_per_room double precision,
    booking_status_int integer,
    source text,
    year_month date,
    total_nights integer,
    revenue_proxy double precision,
    ym text
);


ALTER TABLE public.unified_reservations OWNER TO cs236;

--
-- PostgreSQL database dump complete
--

\unrestrict gfhlQRDDY0Tc6rencLImfhTzOsObeEColFN8PaUmyqjhusEs5OQ3ipjn7zZnb1W

