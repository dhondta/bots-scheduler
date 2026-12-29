/**
 * View of the settings, i.e. the profile of the organization.
 */
require.config({
  paths: {
    'jquery': 'vendor/jquery',
    'underscore': 'vendor/underscore',
    'backbone': 'vendor/backbone',
    'select2': 'vendor/select2',
    'config': 'config',
    'utils': 'utils'
  },
  shim: {
    'backbone': {
      deps: ['underscore', 'jquery'],
      exports: 'Backbone'
    },
    'select2': {
      deps: ['jquery']
    }
  }
});

define(['utils', 'config', 'backbone', 'select2'], function(utils, config) {
  'use strict';
  return Backbone.View.extend({
    el: '#organization-form',
    events: {
      'submit': 'save',
      'change #organization-sectors': 'renderActivities'
    },
    load: function() {
      // no saving before the profile is loaded, otherwise it would be emptied
      this.$('button[type=submit]').prop('disabled', true);
      this.showError('');
      $.ajax({url: config.organization_url, cache: false}).done(_.bind(this.render, this)).fail(_.bind(function(err) {
        this.showError('The settings could not be loaded: ' + (err.statusText || 'no response'));
      }, this));
    },
    render: function(response) {
      var organization = response.organization, sectors = $('#organization-sectors'),
          countries = $('#organization-countries');
      this.sectors = response.vocabularies.sectors;
      if (!sectors.children().length) {
        _.each(this.sectors, function(s) {
          // the names used by MISP are searched too, e.g. "Bank" for "Financial services"
          $('<option>').val(s.value).text(s.label).attr('data-search', s.misp.join('\n')).appendTo(sectors);
        });
        _.each(_.sortBy(response.vocabularies.countries, function(c) {return c.label.normalize('NFD');}), function(c) {
          $('<option>').val(c.value).text(c.label + ' (' + c.value + ')').appendTo(countries);
        });
        sectors.add(countries).select2({
          width: '100%',
          matcher: function(term, text, option) {
            return (text + '\n' + ($(option).attr('data-search') || '')).toUpperCase().indexOf(term.toUpperCase()) >= 0;
          }
        });
      }
      $('#organization-name').val(organization.name);
      $('#organization-aliases').val(organization.aliases.join('\n'));
      $('#organization-domains').val(organization.domains.join('\n'));
      sectors.select2('val', organization.sectors);
      countries.select2('val', organization.countries);
      this.renderActivities();
      this.$('button[type=submit]').prop('disabled', false);
    },
    renderActivities: function() {
      var selected = $('#organization-sectors').val() || [];
      var names = _.uniq(_.flatten(_.map(this.sectors, function(s) {
        return _.contains(selected, s.value) ? s.ransomwarelive : [];
      }))).sort();
      $('#organization-activities').text(!selected.length ? '' : 'Compared with the victims of ransomware in: ' +
                                         (names.join(', ') || 'none, as Ransomware.live has no such sector') + '.');
    },
    showError: function(message) {
      $('#organization-error').text(message).toggle(message !== '');
    },
    save: function(e) {
      e.preventDefault();
      var lines = function(id) {
        return _.filter(_.map($(id).val().split('\n'), $.trim), function(l) {return l !== '';});
      };
      this.$('button[type=submit]').prop('disabled', true);
      this.showError('');
      $.ajax({
        url: config.organization_url,
        type: 'PUT',
        contentType: 'application/json; charset=utf-8',
        data: JSON.stringify({
          name: $('#organization-name').val(),
          aliases: lines('#organization-aliases'),
          domains: lines('#organization-domains'),
          sectors: $('#organization-sectors').val() || [],
          countries: $('#organization-countries').val() || []
        })
      }).done(_.bind(function(response) {
        this.render(response);
        utils.alertSuccess('Success! The settings are saved.');
      }, this)).fail(_.bind(function(err) {
        this.showError('Not saved: ' + ((err.responseJSON && err.responseJSON.error) || err.statusText));
        this.$('button[type=submit]').prop('disabled', false);
      }, this));
    }
  });
});
